// Causal accounting for the V9 relay snapshot. No ns-3 dependency, so it can be unit tested alone (test_core.cpp).
// v9_reference.py mirrors these semantics; keep the two in step. All times are integer nanoseconds.
#pragma once
#include <algorithm>
#include <cstdint>
#include <map>
#include <set>
#include <utility>
#include <vector>

namespace v9 {

// PHY occupation as announced by WifiPhyListener: start time plus expected duration, known at the start.
struct Intervals {
  enum Kind { TX = 0, RX = 1, CCA = 2 };
  struct I { int64_t a, b; Kind k; };
  std::vector<I> v;
  int lastRx = -1;

  void Add(int64_t now, int64_t dur, Kind k) {
    if (dur <= 0) return;
    if (k == TX) EndRx(now);  // a transmission aborts an ongoing reception
    v.push_back({now, now + dur, k});
    if (k == RX) lastRx = (int)v.size() - 1;
  }
  void EndRx(int64_t now) {
    if (lastRx >= 0 && v[lastRx].b > now) v[lastRx].b = std::max(v[lastRx].a, now);
    lastRx = -1;
  }
  // Measure of the union inside [from, cutoff). kindMask bit k selects Kind k.
  int64_t Measure(int64_t from, int64_t cutoff, unsigned kindMask) const {
    std::vector<std::pair<int64_t, int64_t>> s;
    for (const auto& i : v) {
      if (!(kindMask & (1u << i.k))) continue;
      const int64_t a = std::max(i.a, from), b = std::min(i.b, cutoff);
      if (b > a) s.push_back({a, b});
    }
    std::sort(s.begin(), s.end());
    int64_t total = 0, end = from;
    for (const auto& p : s) {
      if (p.second <= end) continue;
      total += p.second - std::max(p.first, end);
      end = p.second;
    }
    return total;
  }
  void DropBefore(int64_t t) {  // keep memory bounded; never call for times still needed
    std::vector<I> keep;
    int newRx = -1;
    for (int i = 0; i < (int)v.size(); i++)
      if (v[i].b > t) { if (i == lastRx) newRx = (int)keep.size(); keep.push_back(v[i]); }
    v.swap(keep);
    lastRx = newRx;
  }
};

struct Snapshot {
  uint32_t acked = 0, nacked = 0, pending = 0, timeoutExchanges = 0, timeoutRepeats = 0;
  int64_t dataAirNs = 0, resolvedAirNs = 0, ackedAirNs = 0;
};

// Relay-to-receiver data attempts, keyed by (tid, sequence number).
struct Ledger {
  enum Out { PENDING = 0, ACKED = 1, NACKED = 2 };
  struct Attempt { int64_t tTx, dur; double share; int64_t tOut; Out out; };
  struct Timeout { int64_t t; bool repeat; };
  std::vector<Attempt> attempts;
  std::map<std::pair<uint8_t, uint16_t>, size_t> latest;
  std::vector<Timeout> timeouts;
  std::set<uint8_t> open;  // tids with an unresolved timed-out exchange

  // One MPDU inside a data PPDU of duration dur carrying nMpdus MPDUs.
  void Tx(int64_t t, int64_t dur, uint32_t nMpdus, uint8_t tid, uint16_t seq) {
    latest[{tid, seq}] = attempts.size();  // an earlier still-pending attempt stays pending
    attempts.push_back({t, dur, 1.0 / nMpdus, -1, PENDING});
  }
  void Outcome(int64_t t, uint8_t tid, uint16_t seq, bool ack) {
    open.erase(tid);
    auto it = latest.find({tid, seq});
    if (it == latest.end()) return;
    Attempt& a = attempts[it->second];
    if (a.out != PENDING) return;  // each attempt is counted once
    a.out = ack ? ACKED : NACKED;
    a.tOut = t;
  }
  // Response timeout of a data PSDU, a BlockAckReq or a single MPDU. Repeats until an outcome belong to one exchange.
  void ResponseTimeout(int64_t t, uint8_t tid) { timeouts.push_back({t, !open.insert(tid).second}); }

  // Cohort: attempts transmitted in [from, cutoff); only outcomes that arrived strictly before cutoff are resolved.
  Snapshot Take(int64_t from, int64_t cutoff) const {
    Snapshot s;
    double air = 0, res = 0, ok = 0;
    for (const auto& a : attempts) {
      if (a.tTx < from || a.tTx >= cutoff) continue;
      const double share = (std::min(a.tTx + a.dur, cutoff) - a.tTx) * a.share;
      air += share;
      if (a.out != PENDING && a.tOut < cutoff) {
        res += a.dur * a.share;
        if (a.out == ACKED) { s.acked++; ok += a.dur * a.share; }
        else s.nacked++;
      } else {
        s.pending++;
      }
    }
    for (const auto& x : timeouts)
      if (x.t >= from && x.t < cutoff) { if (x.repeat) s.timeoutRepeats++; else s.timeoutExchanges++; }
    s.dataAirNs = (int64_t)(air + 0.5);
    s.resolvedAirNs = (int64_t)(res + 0.5);
    s.ackedAirNs = (int64_t)(ok + 0.5);
    return s;
  }
};

// Telemetry payload: ten big-endian uint32 fields. Report payload: window and count.
constexpr uint32_t kTelemetryBytes = 40, kReportBytes = 8;
static_assert(kTelemetryBytes + kReportBytes <= 384, "feedback payload budget");

}  // namespace v9
