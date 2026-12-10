#pragma once

typedef enum { SESSION_IDLE = 0, SESSION_RUNNING = 1 } session_state_t;
typedef enum { SESSION_EVENT_START_READY, SESSION_EVENT_START_NOT_READY, SESSION_EVENT_STOP,
               SESSION_EVENT_HEARTBEAT_MATCH, SESSION_EVENT_HEARTBEAT_OTHER,
               SESSION_EVENT_HEARTBEAT_TIMEOUT, SESSION_EVENT_WIFI_LOST,
               SESSION_EVENT_OTHER_FRAME, SESSION_EVENT_COMMAND_DROPPED } session_event_t;
enum { SESSION_ACTION_NONE = 0, SESSION_ACTION_START = 1, SESSION_ACTION_STOP = 2,
       SESSION_ACTION_ACK_NOT_READY = 4, SESSION_ACTION_RENEW_WATCHDOG = 8,
       SESSION_ACTION_RESPOND_STATUS = 16 };
typedef struct { session_state_t state; unsigned actions; } session_transition_t;

/* Pure transition: inputs fully describe the state change; no hidden state. */
session_transition_t session_fsm_transition(session_state_t state, session_event_t event);
