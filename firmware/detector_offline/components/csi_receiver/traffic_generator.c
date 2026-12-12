// ICMP echo requests to the gateway (the emitter) every PING_INTERVAL_MS. The echo replies
// are the CSI source.
//
// Requests never wait for replies. ESP-IDF's esp_ping waited up to PING_TIMEOUT_MS for each
// reply before sending the next request, so one late reply under Wi-Fi contention stopped
// the whole stream: in test339 (2026-11-26) the receiver sent only ~60 requests/s while
// the channel was busy, although ~93 % of them were answered.
//
// - A small task wakes every PING_INTERVAL_MS (xTaskDelayUntil, the same pacing as
//   esp_ping) and hands one tick to the lwIP thread through a preallocated message.
// - In the lwIP thread, the tick times out old requests and sends the next one with the raw
//   API. A raw receive callback matches each echo reply as it arrives, so bursts of
//   replies are all counted (a raw socket queues only 6 packets).
// - ping_tracker.c does the bookkeeping. Every request, reply and timeout is handled in the
//   lwIP thread; only the STAT counters are shared with other tasks.

#include <stdbool.h>
#include <stdint.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "freertos/portmacro.h"
#include "esp_timer.h"
#include "lwip/def.h"
#include "lwip/icmp.h"
#include "lwip/inet_chksum.h"
#include "lwip/ip_addr.h"
#include "lwip/pbuf.h"
#include "lwip/raw.h"
#include "lwip/tcpip.h"
#include "csi_config.h"
#include "ping_tracker.h"
#include "traffic_generator.h"

#define PING_ID 0x5753u                           // Echo identifier of our requests ("WS").
#define PING_TASK_STACK_SIZE 2048                 // Bytes: the pacing task only waits and posts.
#define ECHO_SIZE (sizeof(struct icmp_echo_hdr) + PING_PAYLOAD_SIZE) // ICMP header + payload.

_Static_assert(ECHO_SIZE <= 0xFFFF, "echo request must fit a pbuf length");

static volatile uint32_t s_ping_ok;               // Requests answered within PING_TIMEOUT_MS.
static volatile uint32_t s_ping_timeout;          // Requests unanswered (or unsent) after it.
static volatile bool s_counting_enabled;          // Counters run only during collector sessions.
static portMUX_TYPE s_counter_mux = portMUX_INITIALIZER_UNLOCKED; // Guards the two counters.

static volatile bool s_running;                   // Requests go out (cleared by stop).
static volatile uint32_t s_target_addr;           // Gateway IPv4 address, network byte order.
static volatile bool s_tick_posted;               // A tick waits in the lwIP queue.

static struct raw_pcb *s_pcb;                     // ICMP raw PCB (lwIP thread only).
static struct tcpip_callback_msg *s_tick_msg;     // Preallocated message that runs one tick.
static ping_tracker_t s_tracker;                  // Unanswered requests (lwIP thread only).
static uint16_t s_next_seq;                       // Sequence number of the next request.

static TaskHandle_t s_task;                       // Pacing task, created on the first start.
static StaticTask_t s_task_buffer;                // Its control block.
static StackType_t s_task_stack[PING_TASK_STACK_SIZE]; // Its stack (StackType_t is a byte).
static SemaphoreHandle_t s_setup_done;            // Signals that the lwIP thread made the PCB.
static StaticSemaphore_t s_setup_done_buffer;     // Its storage.

// Add to a STAT counter while a collector session counts.
static void count(volatile uint32_t *counter, uint32_t amount)
{
    if (amount == 0)
        return;
    portENTER_CRITICAL(&s_counter_mux);
    if (s_counting_enabled)
        *counter += amount;
    portEXIT_CRITICAL(&s_counter_mux);
}

// Raw receive callback (lwIP thread), called for every incoming ICMP packet with the IPv4
// header still in front. Consumes our echo replies and leaves everything else to lwIP.
static u8_t on_icmp(void *arg, struct raw_pcb *pcb, struct pbuf *p, const ip_addr_t *addr)
{
    (void)arg;
    (void)pcb;
    if (!IP_IS_V4(addr) || ip4_addr_get_u32(ip_2_ip4(addr)) != s_target_addr || p->tot_len == 0)
        return 0;
    u16_t header_len = (u16_t)((pbuf_get_at(p, 0) & 0x0Fu) * 4u); // IPv4 header length.
    struct icmp_echo_hdr echo;                    // Copy of the reply's ICMP header.
    if (pbuf_copy_partial(p, &echo, sizeof(echo), header_len) != sizeof(echo) ||
        echo.type != ICMP_ER || echo.id != lwip_htons(PING_ID))
        return 0;
    if (ping_tracker_reply(&s_tracker, lwip_ntohs(echo.seqno)))
        count(&s_ping_ok, 1);
    pbuf_free(p);
    return 1;
}

// Build and send one echo request (lwIP thread). A request that cannot be sent counts as a
// timeout at once: no reply can come.
static void send_request(int64_t now_us)
{
    uint16_t seq = s_next_seq++;                  // Sequence number of this request.
    struct pbuf *p = pbuf_alloc(PBUF_IP, (u16_t)ECHO_SIZE, PBUF_RAM); // Room for the IP header.
    if (p == NULL)
    {
        count(&s_ping_timeout, 1);
        return;
    }
    struct icmp_echo_hdr *echo = (struct icmp_echo_hdr *)p->payload; // Header at the start.
    echo->type = ICMP_ECHO;
    echo->code = 0;
    echo->id = lwip_htons(PING_ID);
    echo->seqno = lwip_htons(seq);
    echo->chksum = 0;
    uint8_t *data = (uint8_t *)p->payload + sizeof(*echo); // Payload, filled like esp_ping.
    for (unsigned i = 0; i < (unsigned)PING_PAYLOAD_SIZE; ++i)
        data[i] = (uint8_t)('A' + i);
    echo->chksum = inet_chksum(p->payload, (u16_t)ECHO_SIZE);
    ip_addr_t target = IPADDR4_INIT(s_target_addr); // Gateway, read once for this request.
    err_t err = raw_sendto(s_pcb, p, &target);    // Copies into the Wi-Fi TX queue.
    pbuf_free(p);
    if (err != ERR_OK)
    {
        count(&s_ping_timeout, 1);
        return;
    }
    count(&s_ping_timeout, ping_tracker_sent(&s_tracker, seq, now_us));
}

// One tick (lwIP thread): time out old requests, then send the next one unless stopped.
static void run_tick(void *ctx)
{
    (void)ctx;
    s_tick_posted = false;
    int64_t now_us = esp_timer_get_time();        // Time of this tick.
    count(&s_ping_timeout, ping_tracker_expire(&s_tracker, now_us, (int64_t)PING_TIMEOUT_MS * 1000));
    if (s_running)
        send_request(now_us);
}

// Create the raw PCB in the lwIP thread, as the raw API requires.
static void create_pcb(void *ctx)
{
    (void)ctx;
    if (s_pcb == NULL)
    {
        s_pcb = raw_new(IP_PROTO_ICMP);
        if (s_pcb != NULL)
            raw_recv(s_pcb, on_icmp, NULL);
    }
    xSemaphoreGive(s_setup_done);
}

// Wake every PING_INTERVAL_MS and hand one tick to the lwIP thread. When the lwIP thread
// has not run the previous tick yet, or this task woke late, that tick is skipped rather
// than sent later in a burst.
static void pacing_task(void *arg)
{
    (void)arg;
    const TickType_t period = pdMS_TO_TICKS(PING_INTERVAL_MS); // Ticks between requests.
    TickType_t last_wake = xTaskGetTickCount();   // Schedule reference for xTaskDelayUntil.
    for (;;)
    {
        if (xTaskDelayUntil(&last_wake, period) == pdFALSE)
            last_wake = xTaskGetTickCount();      // Late: restart the schedule, no catch-up.
        if (s_tick_posted)
            continue;
        s_tick_posted = true;
        if (tcpip_callbackmsg_trycallback(s_tick_msg) != ERR_OK)
            s_tick_posted = false;
    }
}

// Create the PCB, the tick message and the pacing task once; later starts reuse them.
static esp_err_t create_once(void)
{
    if (s_task != NULL)
        return ESP_OK;
    if (s_setup_done == NULL)
        s_setup_done = xSemaphoreCreateBinaryStatic(&s_setup_done_buffer);
    if (tcpip_callback(create_pcb, NULL) != ERR_OK)
        return ESP_FAIL;
    xSemaphoreTake(s_setup_done, portMAX_DELAY);
    if (s_pcb == NULL)
        return ESP_ERR_NO_MEM;
    if (s_tick_msg == NULL)
        s_tick_msg = tcpip_callbackmsg_new(run_tick, NULL);
    if (s_tick_msg == NULL)
        return ESP_ERR_NO_MEM;
    s_task = xTaskCreateStatic(pacing_task, "ping", PING_TASK_STACK_SIZE, NULL, PING_TASK_PRIORITY,
                               s_task_stack, &s_task_buffer);
    return s_task != NULL ? ESP_OK : ESP_FAIL;
}

esp_err_t traffic_generator_start(const esp_ip4_addr_t *target)
{
    if (target == NULL || PING_INTERVAL_MS == 0 || pdMS_TO_TICKS(PING_INTERVAL_MS) == 0 ||
        PING_TIMEOUT_MS == 0)
        return ESP_ERR_INVALID_ARG;
    if (s_running)
        return ESP_ERR_INVALID_STATE;
    esp_err_t err = create_once();                // Result of the one-time setup.
    if (err != ESP_OK)
        return err;
    s_target_addr = target->addr;
    s_running = true;
    return ESP_OK;
}

esp_err_t traffic_generator_stop(void)
{
    if (!s_running)
        return ESP_ERR_INVALID_STATE;
    s_running = false;                            // Ticks still time out pending requests.
    return ESP_OK;
}

esp_err_t traffic_generator_restart(const esp_ip4_addr_t *target)
{
    if (target == NULL)
        return ESP_ERR_INVALID_ARG;
    if (!s_running)
        return traffic_generator_start(target);
    s_target_addr = target->addr;                 // The next request goes to the new gateway.
    return ESP_OK;
}

traffic_generator_stats_t traffic_generator_get_stats(void)
{
    return (traffic_generator_stats_t){
        .replies = s_ping_ok,
        .timeouts = s_ping_timeout,
    };
}

void traffic_generator_reset_stats(void)
{
    portENTER_CRITICAL(&s_counter_mux);
    s_ping_ok = 0;
    s_ping_timeout = 0;
    portEXIT_CRITICAL(&s_counter_mux);
}

void traffic_generator_pause_counting(void)
{
    portENTER_CRITICAL(&s_counter_mux); s_counting_enabled = false; portEXIT_CRITICAL(&s_counter_mux);
}

void traffic_generator_resume_counting(void)
{
    portENTER_CRITICAL(&s_counter_mux); s_counting_enabled = true; portEXIT_CRITICAL(&s_counter_mux);
}
