"""Host tests for firmware/components/csi_receiver/ping_tracker.c.

traffic_generator.c sends a ping every PING_INTERVAL_MS without waiting for replies. The
tracker decides which replies count as ping_ok and which requests count as ping_timeout,
which are the STAT counters the collector records.
"""
import ctypes

import pytest

import c_build

SLOTS = 64
TIMEOUT_US = 30_000
INTERVAL_US = 10_000


class Tracker(ctypes.Structure):
    _fields_ = [('sent_us', ctypes.c_int64 * SLOTS),
                ('seq', ctypes.c_uint16 * SLOTS),
                ('pending', ctypes.c_bool * SLOTS)]


@pytest.fixture(scope='module')
def lib():
    if not c_build.available():
        pytest.skip(c_build.SKIP_REASON)
    library = ctypes.CDLL(str(c_build.build_library(
        'ping_tracker', ('firmware/components/csi_receiver/ping_tracker.c',),
        ('ping_tracker_reset', 'ping_tracker_sent', 'ping_tracker_reply', 'ping_tracker_expire'),
        ('firmware/components/csi_receiver',))))
    library.ping_tracker_sent.argtypes = (ctypes.POINTER(Tracker), ctypes.c_uint16, ctypes.c_int64)
    library.ping_tracker_sent.restype = ctypes.c_uint32
    library.ping_tracker_reply.argtypes = (ctypes.POINTER(Tracker), ctypes.c_uint16)
    library.ping_tracker_reply.restype = ctypes.c_bool
    library.ping_tracker_expire.argtypes = (ctypes.POINTER(Tracker), ctypes.c_int64, ctypes.c_int64)
    library.ping_tracker_expire.restype = ctypes.c_uint32
    library.ping_tracker_reset.argtypes = (ctypes.POINTER(Tracker),)
    return library


@pytest.fixture
def tracker(lib):
    state = Tracker()
    lib.ping_tracker_reset(ctypes.byref(state))
    return ctypes.byref(state)


def test_reply_within_timeout_counts_once(lib, tracker):
    assert lib.ping_tracker_sent(tracker, 7, 1_000_000) == 0
    assert lib.ping_tracker_reply(tracker, 7)
    assert not lib.ping_tracker_reply(tracker, 7)        # duplicate
    assert lib.ping_tracker_expire(tracker, 1_000_000 + 10 * TIMEOUT_US, TIMEOUT_US) == 0


def test_unanswered_request_times_out_once_and_its_late_reply_is_ignored(lib, tracker):
    lib.ping_tracker_sent(tracker, 3, 0)
    assert lib.ping_tracker_expire(tracker, TIMEOUT_US - 1, TIMEOUT_US) == 0
    assert lib.ping_tracker_expire(tracker, TIMEOUT_US, TIMEOUT_US) == 1
    assert lib.ping_tracker_expire(tracker, 2 * TIMEOUT_US, TIMEOUT_US) == 0
    assert not lib.ping_tracker_reply(tracker, 3)        # late: CSI still captured, not ping_ok


def test_requests_keep_flowing_while_replies_are_late(lib, tracker):
    """The esp_ping failure mode: replies delayed by a busy channel no longer stop requests."""
    ok = timeouts = 0
    delay_us = 25_000                                     # every reply 25 ms late, under the timeout
    arrivals = []
    for seq in range(100):                                # one second of pings
        now = seq * INTERVAL_US
        while arrivals and arrivals[0][0] <= now:
            ok += lib.ping_tracker_reply(tracker, arrivals.pop(0)[1])
        timeouts += lib.ping_tracker_expire(tracker, now, TIMEOUT_US)
        timeouts += lib.ping_tracker_sent(tracker, seq, now)
        arrivals.append((now + delay_us, seq))
    for _, seq in arrivals:
        ok += lib.ping_tracker_reply(tracker, seq)
    assert (ok, timeouts) == (100, 0)


def test_reply_to_a_sequence_never_sent_is_ignored(lib, tracker):
    lib.ping_tracker_sent(tracker, 5, 0)
    assert not lib.ping_tracker_reply(tracker, 5 + SLOTS)  # same slot, other sequence
    assert lib.ping_tracker_reply(tracker, 5)


def test_slot_reused_before_timeout_counts_the_old_request_as_timeout(lib, tracker):
    lib.ping_tracker_sent(tracker, 1, 0)
    assert lib.ping_tracker_sent(tracker, 1 + SLOTS, INTERVAL_US) == 1
    assert not lib.ping_tracker_reply(tracker, 1)
    assert lib.ping_tracker_reply(tracker, 1 + SLOTS)


def test_sequence_wraps_around(lib, tracker):
    lib.ping_tracker_sent(tracker, 0xFFFF, 0)
    lib.ping_tracker_sent(tracker, 0, INTERVAL_US)
    assert lib.ping_tracker_reply(tracker, 0xFFFF)
    assert lib.ping_tracker_reply(tracker, 0)
