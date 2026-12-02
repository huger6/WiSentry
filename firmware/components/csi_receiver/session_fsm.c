#include "session_fsm.h"

session_transition_t session_fsm_transition(session_state_t state, session_event_t event)
{
    session_transition_t result = { state, SESSION_ACTION_NONE };
    if (event == SESSION_EVENT_START_READY) {
        result.state = SESSION_RUNNING;
        result.actions = SESSION_ACTION_START | SESSION_ACTION_RENEW_WATCHDOG;
    } else if (event == SESSION_EVENT_START_NOT_READY) {
        result.actions = SESSION_ACTION_ACK_NOT_READY;
    } else if (event == SESSION_EVENT_HEARTBEAT_MATCH && state == SESSION_RUNNING) {
        result.actions = SESSION_ACTION_RENEW_WATCHDOG | SESSION_ACTION_RESPOND_STATUS;
    } else if (event == SESSION_EVENT_HEARTBEAT_MATCH || event == SESSION_EVENT_HEARTBEAT_OTHER) {
        result.actions = SESSION_ACTION_RESPOND_STATUS;
    } else if ((event == SESSION_EVENT_STOP || event == SESSION_EVENT_HEARTBEAT_TIMEOUT ||
                event == SESSION_EVENT_WIFI_LOST) && state == SESSION_RUNNING) {
        result.state = SESSION_IDLE;
        result.actions = SESSION_ACTION_STOP;
    }
    return result;
}
