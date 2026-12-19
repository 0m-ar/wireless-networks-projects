// V12 repeated rate intervention. V9 application and radio model, plus causal control and timing.
#include "decision.hpp"
#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/mobility-module.h"
#include "ns3/wifi-module.h"
#include "ns3/propagation-module.h"
#include "ns3/traffic-control-module.h"
#include "v9_core.hpp"
#include <array>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <map>
#include <memory>
#include <sstream>
#include <vector>
using namespace ns3;

namespace {
constexpr int NN = 5, NU = 6;  // S,R,D,X,Y and "unknown" (= index 5)
constexpr int UNKNOWN = 5, W = 16;
const char* const NAME[NN] = {"S", "R", "D", "X", "Y"};

struct Cfg {
  // losses in dB, symmetric
  double lossSR = 60.76, lossRD = 65.87, lossSD = 95.14, lossSX = 65, lossSY = 125, lossRX = 65, lossRY = 125, lossDX = 68, lossDY = 100, lossXY = 55;
  double wallLoss = 0;  // 0 = no wall in this run
  double accessDist = 5, backhaulDist = 9, rate = 100, relayMbps = 0, externalMbps = 0, txPower = 20;
  uint32_t width = 80, mcs = 5, eventStartMs = 18500, eventDurationMs = 24000;
  uint32_t suppressReport = 0, suppressEcho = 0, suppressTelemetry = 0;
  std::string queue = "fqcodel", rateManager = "constant", out = "v9", pcap = "";
  uint32_t eventLog = 0;
  double blankRdMs = -1, blankRdDurMs = 0;  // TEST ONLY: R-D set to 200 dB for this interval (whole-PPDU loss injection)
  std::string policy="fixed";
  uint64_t run = 1;
} C;

// ---------- time helpers (simulation starts traffic at 1 s) ----------
inline int64_t NowNs() { return Simulator::Now().GetNanoSeconds(); }
inline int64_t Ws(int w) { return (1 + 6 * (int64_t)w) * 1000000000LL; }
inline int Widx() { const double t = Simulator::Now().GetSeconds() - 1; if (t < 0) return 0; const int w = (int)(t / 6); return (w > W ? W : w) + 1; }
inline int64_t EvStart() { return Ws(0) + (int64_t)C.eventStartMs * 1000000LL; }
inline int64_t EvEnd() { return EvStart() + (int64_t)C.eventDurationMs * 1000000LL; }
inline bool InEvent() { const int64_t t = NowNs(); return t >= EvStart() && t < EvEnd(); }

// ---------- per-window link and node counters (ground truth) ----------
struct LinkCnt {
  double txData = 0, dataAirUs = 0, ctrlAirUs = 0, rxN = 0, overheard = 0, acked = 0, nacked = 0, ackedRetry = 0, nackedRetry = 0;
  double mpduTimeout = 0, psduTimeout = 0;
  double macDrop[4] = {0}, phy[32] = {0};
};
struct NodeCnt { double txUs = 0, rxUs = 0, busyUs = 0, samples = 0, qdSum = 0, qdMax = 0, beSum = 0, beMax = 0, mqSum = 0, mqMax = 0, tcDropIn = 0, tcDropOut = 0; };
std::vector<LinkCnt> g_lc((W + 2) * NU * NU);
std::vector<NodeCnt> g_nc((W + 2) * NN);
inline LinkCnt& LC(int tx, int rx) { return g_lc[(size_t)Widx() * NU * NU + tx * NU + rx]; }
inline NodeCnt& NC(int n) { return g_nc[(size_t)Widx() * NN + n]; }

Ptr<QueueDisc> g_root[NN], g_be[NN];
Ptr<WifiMacQueue> g_mq[NN];
Ptr<WifiPhy> g_phy[NN];
std::ofstream g_events;
v9::Intervals g_relayPhy;
v9::Ledger g_ledger;
std::map<std::string, uint64_t> g_modes;  // node|mode|width|nss|gi_ns -> PPDUs (actual TXVECTORs)

void Event(int node, const char* kind, int peer, int64_t dur, double a, double b) {
  if (C.eventLog) g_events << NowNs() << ',' << node << ',' << kind << ',' << peer << ',' << dur << ',' << a << ',' << b << '\n';
}

inline int NodeFromMac(Mac48Address a) {
  uint8_t b[6];
  a.CopyTo(b);
  for (int i = 0; i < 5; i++) if (b[i]) return UNKNOWN;
  return (b[5] >= 1 && b[5] <= NN) ? b[5] - 1 : UNKNOWN;
}
// Aggregated MPDUs seen by the sniffer carry a 4-byte A-MPDU subframe header (signature 0x4E) before the MAC header.
inline bool Hdr(Ptr<const Packet> p, WifiMacHeader& h) {
  if (p->GetSize() < 10) return false;
  uint8_t b[4];
  p->CopyData(b, 4);
  if (b[3] == 0x4E) { auto q = p->Copy(); q->RemoveAtStart(4); return q->GetSize() >= 10 && q->PeekHeader(h) > 0; }
  return p->PeekHeader(h) > 0;
}

// ---------- traces ----------
void DRx(uint32_t node, Ptr<const Packet> p, uint16_t, WifiTxVector, MpduInfo, SignalNoiseDbm, uint16_t) {
  WifiMacHeader h;
  int tx = UNKNOWN;
  const bool ok = Hdr(p, h);
  if (ok) tx = NodeFromMac(h.GetAddr2());
  auto& c = LC(tx, node);
  c.rxN++;
  if (ok && !h.GetAddr1().IsGroup() && NodeFromMac(h.GetAddr1()) != (int)node) c.overheard++;
}
void DDrop(uint32_t node, Ptr<const Packet> p, WifiPhyRxfailureReason r) {
  WifiMacHeader h;
  int tx = UNKNOWN;
  if (Hdr(p, h)) tx = NodeFromMac(h.GetAddr2());
  const int k = (int)r;
  LC(tx, node).phy[k > 31 ? 31 : k]++;
}
void DPsdu(uint32_t node, WifiConstPsduMap psdus, WifiTxVector v, double) {
  const Time d = WifiPhy::CalculateTxDuration(psdus, v, g_phy[node]->GetPhyBand());
  {
    std::ostringstream k;
    k << node << '|' << v.GetMode().GetUniqueName() << '|' << v.GetChannelWidth() << '|' << (int)v.GetNss() << '|' << v.GetGuardInterval().GetNanoSeconds();
    g_modes[k.str()]++;
  }
  for (const auto& kv : psdus) {
    Ptr<const WifiPsdu> psdu = kv.second;
    const int rx = NodeFromMac(psdu->GetAddr1());
    auto& c = LC(node, rx);
    const bool data = psdu->GetHeader(0).IsData();
    if (data) { c.txData++; c.dataAirUs += d.GetNanoSeconds() / 1000.; }
    else c.ctrlAirUs += d.GetNanoSeconds() / 1000.;
    Event(node, data ? "txdata" : "txctrl", rx, d.GetNanoSeconds(), 0, 0);
    if (node == 1 && rx == 2 && psdu->GetHeader(0).IsQosData()) {
      const uint32_t n = psdu->GetNMpdus();
      for (const auto& m : *PeekPointer(psdu)) {
        const WifiMacHeader& h = m->GetHeader();
        g_ledger.Tx(NowNs(), d.GetNanoSeconds(), n, h.GetQosTid(), h.GetSequenceNumber());
        Event(1, "mpdu", 2, d.GetNanoSeconds(), h.GetSequenceNumber(), n + 1000 * h.GetQosTid());
      }
    }
  }
}
void Outcome(uint32_t node, Ptr<const WifiMpdu> m, bool ack) {
  const WifiMacHeader& h = m->GetHeader();
  const int rx = NodeFromMac(h.GetAddr1());
  auto& c = LC(node, rx);
  if (ack) { c.acked++; if (h.IsRetry()) c.ackedRetry++; }
  else { c.nacked++; if (h.IsRetry()) c.nackedRetry++; }
  if (node == 1 && rx == 2 && h.IsQosData()) {
    g_ledger.Outcome(NowNs(), h.GetQosTid(), h.GetSequenceNumber(), ack);
    Event(1, ack ? "ack" : "nack", 2, 0, h.GetSequenceNumber(), h.GetQosTid());
  }
}
void DAck(uint32_t node, Ptr<const WifiMpdu> m) { Outcome(node, m, true); }
void DNack(uint32_t node, Ptr<const WifiMpdu> m) { Outcome(node, m, false); }
void DMacDrop(uint32_t node, WifiMacDropReason r, Ptr<const WifiMpdu> m) {
  const int k = (int)r;
  LC(node, NodeFromMac(m->GetHeader().GetAddr1())).macDrop[k > 3 ? 3 : k]++;
}
// The timer fires exactly one of the two traces per expiry: MPDU (normal Ack) or PSDU (BlockAck or BlockAckReq).
void MpduTimeout(uint32_t node, uint8_t, Ptr<const WifiMpdu> m, const WifiTxVector&) {
  const WifiMacHeader& h = m->GetHeader();
  const int rx = NodeFromMac(h.GetAddr1());
  LC(node, rx).mpduTimeout++;
  if (node == 1 && rx == 2 && h.IsQosData()) { g_ledger.ResponseTimeout(NowNs(), h.GetQosTid()); Event(1, "timeout", 2, 0, h.GetQosTid(), 0); }
}
void PsduTimeout(uint32_t node, uint8_t, Ptr<const WifiPsdu> psdu, const WifiTxVector&) {
  const int rx = NodeFromMac(psdu->GetAddr1());
  LC(node, rx).psduTimeout++;
  if (node != 1 || rx != 2) return;
  const WifiMacHeader& h = psdu->GetHeader(0);
  uint8_t tid = 0;
  if (h.IsBlockAckReq()) {
    CtrlBAckRequestHeader bar;
    psdu->GetPayload(0)->PeekHeader(bar);
    tid = bar.GetTidInfo();
  } else if (h.IsQosData()) {
    tid = h.GetQosTid();
  } else {
    return;
  }
  g_ledger.ResponseTimeout(NowNs(), tid);
  Event(1, "timeout", 2, 0, tid, 1);
}
// State trace: used only for per-window node totals and as the offline cross-check. It logs RX/CCA late, so never for telemetry.
void DState(uint32_t node, Time start, Time dur, WifiPhyState st) {
  const double t = start.GetSeconds() - 1;
  int w = t < 0 ? 0 : (int)(t / 6) + 1;
  if (w > W + 1) w = W + 1;
  auto& c = g_nc[(size_t)w * NN + node];
  const double us = dur.GetNanoSeconds() / 1000.;
  if (st == WifiPhyState::TX) c.txUs += us;
  else if (st == WifiPhyState::RX) c.rxUs += us;
  else if (st == WifiPhyState::CCA_BUSY) c.busyUs += us;
  if (C.eventLog && node == 1 && st != WifiPhyState::IDLE)
    g_events << start.GetNanoSeconds() << ",1,state," << (int)st << ',' << dur.GetNanoSeconds() << ",0,0\n";
}
void SignalArrival(uint32_t node, Ptr<const WifiPpdu> ppdu, double rxDbm, Time dur) {
  int from = UNKNOWN;
  auto psdu = ppdu->GetPsdu();
  if (psdu && psdu->GetNMpdus() > 0) from = NodeFromMac(psdu->GetAddr2());  // ACK/CTS carry no TA: unknown
  Event(node, "arrival", from, dur.GetNanoSeconds(), rxDbm, 0);
}
void DTcIn(uint32_t node, Ptr<const QueueDiscItem>, const char*) { NC(node).tcDropIn++; }
void DTcOut(uint32_t node, Ptr<const QueueDiscItem>, const char*) { NC(node).tcDropOut++; }
void SampleQueues() {
  for (int n = 0; n < NN; n++) {
    auto& c = NC(n);
    const double q = g_root[n]->GetNPackets(), be = g_be[n]->GetNPackets(), m = g_mq[n]->GetNPackets();
    c.samples++;
    c.qdSum += q; c.qdMax = std::max(c.qdMax, q);
    c.beSum += be; c.beMax = std::max(c.beMax, be);
    c.mqSum += m; c.mqMax = std::max(c.mqMax, m);
  }
  Simulator::Schedule(MilliSeconds(10), &SampleQueues);
}

// Causal PHY occupation at the relay: callbacks arrive at the start of each activity with its expected duration.
class RelayListener : public WifiPhyListener {
 public:
  void NotifyRxStart(Time d) override { g_relayPhy.Add(NowNs(), d.GetNanoSeconds(), v9::Intervals::RX); }
  void NotifyRxEndOk() override { g_relayPhy.EndRx(NowNs()); }
#ifdef WIFI_V10_NS344
  void NotifyRxEndError() override { g_relayPhy.EndRx(NowNs()); }
#else
  void NotifyRxEndError(const WifiTxVector&) override { g_relayPhy.EndRx(NowNs()); }
#endif
  void NotifyTxStart(Time d, dBm_u) override { g_relayPhy.Add(NowNs(), d.GetNanoSeconds(), v9::Intervals::TX); }
  void NotifyCcaBusyStart(Time d, WifiChannelListType t, const std::vector<Time>&) override {
    if (t == WIFI_CHANLIST_PRIMARY) g_relayPhy.Add(NowNs(), d.GetNanoSeconds(), v9::Intervals::CCA);
  }
  void NotifySwitchingStart(Time) override {}
  void NotifySleep() override {}
  void NotifyOff() override {}
  void NotifyWakeup() override {}
  void NotifyOn() override {}
};

// ---------- application ----------
Ptr<Packet> Encode(const std::vector<uint32_t>& f, uint32_t size) {
  NS_ABORT_MSG_IF(size < 4 * f.size() || size > 2048, "bad packet size");
  std::vector<uint8_t> buf(size, 0);
  for (size_t i = 0; i < f.size(); i++) for (int k = 0; k < 4; k++) buf[4 * i + k] = (f[i] >> (24 - 8 * k)) & 255;
  return Create<Packet>(buf.data(), size);
}
bool Decode(Ptr<Packet> p, std::vector<uint32_t>& f, size_t n) {
  if (p->GetSize() < 4 * n) return false;
  std::vector<uint8_t> h(4 * n);
  p->CopyData(h.data(), h.size());
  f.assign(n, 0);
  for (size_t i = 0; i < n; i++) for (int k = 0; k < 4; k++) f[i] = (f[i] << 8) | h[4 * i + k];
  return true;
}
struct IdSet {
  std::vector<uint8_t> f;
  size_t n = 0;
  bool insert(uint32_t id) {
    NS_ABORT_MSG_IF(id > 4000000, "id out of range");
    if (id >= f.size()) f.resize(std::max<size_t>(id + 1, f.size() * 2), 0);
    if (f[id]) return false;
    f[id] = 1; n++;
    return true;
  }
};
struct EchoRec { int64_t sent = -1, echo = -1, arrived = -1; bool accepted = false, suppressed = false; };
struct Window {
  uint32_t attempted = 0, accepted = 0, relayReceived = 0, relayAccepted = 0;
  uint32_t atSnapshot = 0, atDecision = 0, atWindowEnd = 0;
  IdSet relay, received;
  std::vector<int64_t> birth;
  double mbps=0, ratio=-1, share=-1;
  int alarm=-1, label=-1, nextUnits=8; std::string action;
  // Measurement only. No field below is read by the controller.
  struct Cohort {
    unsigned offered=0, delivered=0, d50=0, d100=0, d200=0;
    void record(int64_t age){
      NS_ABORT_MSG_IF(age<0, "negative packet age");
      ++delivered; d50+=age<=50000000; d100+=age<=100000000; d200+=age<=200000000;
    }
  } all,event;

  std::array<EchoRec, 10> probe;
  bool reportSuppressed = false, reportSent = false, telemetrySuppressed = false, telemetrySent = false;
  uint32_t reportValue = 0;
  int receivedReport=-1;
  int64_t reportForwarded = -1, reportArrived = -1, telemetryArrived = -1;
  std::array<uint32_t, 10> telemetry{};  // as sent
  std::array<uint32_t, 10> telemetryGot{};
};
struct Flow { uint32_t sent = 0, received = 0; };

class App {
 public:
  std::array<Window, W> w;
  live::Controller ctrl;
  Flow relayFlow, extFlow;
  uint64_t bytes[6] = {0};  // report hop1, report hop2, telemetry hop1, probe bytes (all hops), relay flow, external flow
  Ptr<Socket> src, relData, dst, relReport, reportRx, bgSrc, bgDst, xSrc, yDst, probeSrc, probeFwd, probeDst, probeBack, telSrc, telRx;
  Ipv4Address ip[NN];

  Ptr<Socket> Bind(Ptr<Node> n, uint16_t port) {
    auto s = Socket::CreateSocket(n, UdpSocketFactory::GetTypeId());
    NS_ABORT_MSG_IF(s->Bind(InetSocketAddress(Ipv4Address::GetAny(), port)) < 0, "bind failed");
    return s;
  }
  void Setup(NodeContainer n, Ipv4InterfaceContainer ips) {
    for (int i = 0; i < NN; i++) ip[i] = ips.GetAddress(i);
    src = Bind(n.Get(0), 9000); relData = Bind(n.Get(1), 9001); dst = Bind(n.Get(2), 9002);
    relReport = Bind(n.Get(1), 9003); reportRx = Bind(n.Get(0), 9004); bgSrc = Bind(n.Get(1), 9005); bgDst = Bind(n.Get(2), 9006);
    xSrc = Bind(n.Get(3), 9020); yDst = Bind(n.Get(4), 9021);
    probeSrc = Bind(n.Get(0), 9010); probeFwd = Bind(n.Get(1), 9011); probeDst = Bind(n.Get(2), 9012); probeBack = Bind(n.Get(1), 9013);
    telSrc = Bind(n.Get(1), 9030); telRx = Bind(n.Get(0), 9031);
    relData->SetRecvCallback(MakeCallback(&App::RelayData, this)); dst->SetRecvCallback(MakeCallback(&App::ReceiveData, this));
    relReport->SetRecvCallback(MakeCallback(&App::RelayReport, this)); reportRx->SetRecvCallback(MakeCallback(&App::ReceiveReport, this));
    bgDst->SetRecvCallback(MakeCallback(&App::ReceiveRelayFlow, this)); yDst->SetRecvCallback(MakeCallback(&App::ReceiveExternal, this));
    probeSrc->SetRecvCallback(MakeCallback(&App::ReceiveProbe, this)); probeFwd->SetRecvCallback(MakeCallback(&App::ForwardProbe, this));
    probeDst->SetRecvCallback(MakeCallback(&App::EchoProbe, this)); probeBack->SetRecvCallback(MakeCallback(&App::ReturnProbe, this));
    telRx->SetRecvCallback(MakeCallback(&App::ReceiveTelemetry, this));
  }
  void Start(int k) {
    w[k].mbps=C.rate*ctrl.factor(k);
    SendData(k);
    for (unsigned j = 0; j < 10; j++) Simulator::Schedule(MilliSeconds(200 + 400 * j), &App::SendProbe, this, k, j);
    Simulator::Schedule(MilliSeconds(4800), &App::Telemetry, this, k);
    Simulator::Schedule(Seconds(5), &App::Report, this, k);
    Simulator::Schedule(MilliSeconds(5950), &App::Decision, this, k);
    Simulator::Schedule(Seconds(6) - NanoSeconds(1), &App::WindowEnd, this, k);
    if (k + 1 < W) Simulator::Schedule(Seconds(6), &App::Start, this, k + 1);
  }
  void SendData(int k) {
    if (NowNs() >= Ws(k) + 4000000000LL) return;
    auto& a = w[k];
    a.birth.push_back(NowNs());
    ++a.all.offered;
    if(InEvent()) ++a.event.offered;
    if (src->SendTo(Encode({(uint32_t)k, a.attempted++}, 1200), 0, InetSocketAddress(ip[1], 9001)) == 1200) a.accepted++;
    Simulator::Schedule(Seconds(9600 / (a.mbps * 1e6)), &App::SendData, this, k);
  }
  // Competing flows run continuously for the event, independent of the window loop.
  void SendRelayFlow() {
    if (NowNs() >= EvEnd()) return;
    if (bgSrc->SendTo(Encode({0, relayFlow.sent}, 1200), 0, InetSocketAddress(ip[2], 9006)) == 1200) { relayFlow.sent++; bytes[4] += 1200; }
    Simulator::Schedule(Seconds(9600 / (C.relayMbps * 1e6)), &App::SendRelayFlow, this);
  }
  void SendExternal() {
    if (NowNs() >= EvEnd()) return;
    if (xSrc->SendTo(Encode({0, extFlow.sent}, 1200), 0, InetSocketAddress(ip[4], 9021)) == 1200) { extFlow.sent++; bytes[5] += 1200; }
    Simulator::Schedule(Seconds(9600 / (C.externalMbps * 1e6)), &App::SendExternal, this);
  }
  void ReceiveRelayFlow(Ptr<Socket> s) { while (auto p = s->Recv()) relayFlow.received++; }
  void ReceiveExternal(Ptr<Socket> s) { while (auto p = s->Recv()) extFlow.received++; }
  void RelayData(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) {
      if (!Decode(p, f, 2) || f[0] >= W) continue;
      auto& a = w[f[0]];
      if (!a.relay.insert(f[1])) continue;
      a.relayReceived++;
      if (s->SendTo(p, 0, InetSocketAddress(ip[2], 9002)) == 1200) a.relayAccepted++;
    }
  }
  void ReceiveData(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) if (Decode(p, f, 2) && f[0] < W) {
      auto& a=w[f[0]];
      NS_ABORT_MSG_IF(f[1]>=a.birth.size(),"unknown sequence");
      if(!a.received.insert(f[1])) continue;
      auto birth=a.birth[f[1]], age=NowNs()-birth;
      a.all.record(age);
      if(birth>=EvStart() && birth<EvEnd()) a.event.record(age);
    }
  }
  void Telemetry(int k) {
    auto& a = w[k];
    const int64_t from = Ws(k), cut = Ws(k) + 4800000000LL;
    const v9::Snapshot s = g_ledger.Take(from, cut);
    const int64_t busy = g_relayPhy.Measure(from, cut, 7);
    a.telemetry = {(uint32_t)k, s.acked, s.nacked, s.timeoutExchanges, s.pending, (uint32_t)(s.dataAirNs / 1000),
                   (uint32_t)(s.resolvedAirNs / 1000), (uint32_t)(s.ackedAirNs / 1000), (uint32_t)(busy / 1000), s.timeoutRepeats};
    Event(1, "snapshot", -1, 0, k, 0);
    g_relayPhy.DropBefore(from);
    a.telemetrySuppressed = C.suppressTelemetry && InEvent();
    if (a.telemetrySuppressed) return;
    std::vector<uint32_t> f(a.telemetry.begin(), a.telemetry.end());
    a.telemetrySent = telSrc->SendTo(Encode(f, v9::kTelemetryBytes), 0, InetSocketAddress(ip[0], 9031)) == (int)v9::kTelemetryBytes;
    if (a.telemetrySent) bytes[2] += v9::kTelemetryBytes;
  }
  void ReceiveTelemetry(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) {
      if (!Decode(p, f, 10) || f[0] >= W || w[f[0]].telemetryArrived >= 0) continue;
      w[f[0]].telemetryArrived = NowNs();
      std::copy(f.begin(), f.end(), w[f[0]].telemetryGot.begin());
    }
  }
  void Report(int k) {
    auto& a = w[k];
    a.atSnapshot = a.received.n;
    a.reportSuppressed = C.suppressReport && InEvent();
    if (a.reportSuppressed) return;
    a.reportValue = a.atSnapshot;
    a.reportSent = dst->SendTo(Encode({(uint32_t)k, a.atSnapshot}, v9::kReportBytes), 0, InetSocketAddress(ip[1], 9003)) == (int)v9::kReportBytes;
    if (a.reportSent) bytes[0] += v9::kReportBytes;
  }
  void RelayReport(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) {
      if (Decode(p, f, 2) && f[0] < W && w[f[0]].reportForwarded < 0) w[f[0]].reportForwarded = NowNs();
      if (s->SendTo(p, 0, InetSocketAddress(ip[0], 9004)) == (int)v9::kReportBytes) bytes[1] += v9::kReportBytes;
    }
  }
  // Every arrival is timestamped, however late. Timeliness is decided offline.
  void ReceiveReport(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) if (Decode(p, f, 2) && f[0] < W && w[f[0]].reportArrived < 0) { w[f[0]].reportArrived = NowNs(); w[f[0]].receivedReport = int(f[1]); }
  }
  void Decision(int k) {
    auto& a=w[k]; a.atDecision=a.received.n;
    std::vector<double> ms;
    for(const auto& q:a.probe)
      if(q.arrived>=0 && q.arrived<=NowNs()) ms.push_back((q.arrived-q.sent)/1e6);
    double n=-1;
    if(a.telemetryArrived>=0 && a.telemetryArrived<=NowNs()){
      double total=double(a.telemetryGot[1])+a.telemetryGot[2];
      if(total>0) n=a.telemetryGot[2]/total;
    }
    const int onTime=(a.reportArrived>=0 && a.reportArrived<=NowNs())?a.receivedReport:-1;
    ctrl.observe(k,ms,n,C.policy,onTime,a.attempted);
    a.ratio=ctrl.ratio; a.share=ctrl.share; a.alarm=ctrl.alarm; a.label=ctrl.label; a.nextUnits=ctrl.units; a.action=ctrl.reason;
  }
  void WindowEnd(int k) { w[k].atWindowEnd = w[k].received.n; }
  void SendProbe(int k, unsigned j) {
    auto& pr = w[k].probe[j];
    pr.sent = NowNs();
    pr.accepted = probeSrc->SendTo(Encode({(uint32_t)k, j}, 64), 0, InetSocketAddress(ip[1], 9011)) == 64;
    if (pr.accepted) bytes[3] += 64;
  }
  void ForwardProbe(Ptr<Socket> s) { while (auto p = s->Recv()) if (s->SendTo(p, 0, InetSocketAddress(ip[2], 9012)) == 64) bytes[3] += 64; }
  void EchoProbe(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) {
      if (!Decode(p, f, 2) || f[0] >= W || f[1] >= 10) continue;
      auto& pr = w[f[0]].probe[f[1]];
      if (C.suppressEcho && InEvent()) { pr.suppressed = true; continue; }
      pr.echo = NowNs();
      if (s->SendTo(p, 0, InetSocketAddress(ip[1], 9013)) == 64) bytes[3] += 64;
    }
  }
  void ReturnProbe(Ptr<Socket> s) { while (auto p = s->Recv()) if (s->SendTo(p, 0, InetSocketAddress(ip[0], 9010)) == 64) bytes[3] += 64; }
  void ReceiveProbe(Ptr<Socket> s) {
    std::vector<uint32_t> f;
    while (auto p = s->Recv()) {
      if (!Decode(p, f, 2) || f[0] >= W || f[1] >= 10) continue;
      auto& pr = w[f[0]].probe[f[1]];
      if (pr.accepted && pr.arrived < 0) pr.arrived = NowNs();
    }
  }
};

// ---------- output ----------
void SaveWindows(App& a) {
  std::ofstream f(C.out + "-windows.csv");
  NS_ABORT_MSG_IF(!f, "cannot write windows");
  f << "window,start_ns,attempted,accepted,relay_received,relay_accepted,at_snapshot,at_decision,at_window_end,delivered_final,"
       "report_suppressed,report_sent,report_value,report_forwarded_ns,report_arrived_ns,"
       "telemetry_suppressed,telemetry_sent,telemetry_arrived_ns";
  const char* tn[10] = {"window", "acked", "nacked", "timeouts", "pending", "data_air_us", "resolved_air_us", "acked_air_us", "busy_us", "timeout_repeats"};
  for (int i = 1; i < 10; i++) f << ",sent_" << tn[i];
  for (int i = 1; i < 10; i++) f << ",got_" << tn[i];
  f << '\n';
  for (int k = 0; k < W; k++) {
    auto& x = a.w[k];
    NS_ABORT_MSG_IF(x.received.n > x.relayAccepted || x.relayAccepted > x.relayReceived || x.relayReceived > x.accepted || x.accepted > x.attempted || x.atSnapshot > x.received.n, "counter audit failed");
    f << k << ',' << Ws(k) << ',' << x.attempted << ',' << x.accepted << ',' << x.relayReceived << ',' << x.relayAccepted << ',' << x.atSnapshot << ',' << x.atDecision << ','
      << x.atWindowEnd << ',' << x.received.n << ',' << x.reportSuppressed << ',' << x.reportSent << ',';
    if (x.reportSent) f << x.reportValue;
    f << ',';
    if (x.reportForwarded >= 0) f << x.reportForwarded;
    f << ',';
    if (x.reportArrived >= 0) f << x.reportArrived;
    f << ',' << x.telemetrySuppressed << ',' << x.telemetrySent << ',';
    if (x.telemetryArrived >= 0) f << x.telemetryArrived;
    for (int i = 1; i < 10; i++) f << ',' << x.telemetry[i];
    for (int i = 1; i < 10; i++) { f << ','; if (x.telemetryArrived >= 0) f << x.telemetryGot[i]; }
    f << '\n';
  }
  std::ofstream p(C.out + "-probes.csv");
  p << "window,probe,sent_ns,accepted,echo_ns,echo_suppressed,arrived_ns\n";
  for (int k = 0; k < W; k++)
    for (int j = 0; j < 10; j++) {
      auto& q = a.w[k].probe[j];
      p << k << ',' << j << ',' << q.sent << ',' << q.accepted << ',';
      if (q.echo >= 0) p << q.echo;
      p << ',' << q.suppressed << ',';
      if (q.arrived >= 0) p << q.arrived;
      p << '\n';
    }
}
void SaveDiag() {
  std::ofstream t(C.out + "-diag.csv");
  t << "window,tx,rx,metric,value\n" << std::setprecision(12);
  auto nm = [](int x) { return x == UNKNOWN ? std::string("U") : std::to_string(x); };
  for (int w = 0; w < W + 2; w++)
    for (int tx = 0; tx < NU; tx++)
      for (int rx = 0; rx < NU; rx++) {
        const LinkCnt& c = g_lc[(size_t)w * NU * NU + tx * NU + rx];
        auto put = [&](const std::string& m, double v) { if (v != 0) t << w - 1 << ',' << nm(tx) << ',' << nm(rx) << ',' << m << ',' << v << '\n'; };
        put("data_psdu", c.txData); put("data_air_us", c.dataAirUs); put("ctrl_air_us", c.ctrlAirUs); put("rx_n", c.rxN); put("overheard_frames", c.overheard);
        put("mac_acked", c.acked); put("mac_nacked", c.nacked); put("mac_acked_retryflag", c.ackedRetry); put("mac_nacked_retryflag", c.nackedRetry);
        put("mpdu_resp_timeout", c.mpduTimeout); put("psdu_resp_timeout", c.psduTimeout);
        static const char* drop[4] = {"mac_drop_failed_enqueue", "mac_drop_expired_lifetime", "mac_drop_retry_limit", "mac_drop_qos_old"};
        for (int k = 0; k < 4; k++) put(drop[k], c.macDrop[k]);
        for (int k = 0; k < 32; k++)
          if (c.phy[k] != 0) { std::ostringstream os; os << "phy_drop_" << static_cast<WifiPhyRxfailureReason>(k); put(os.str(), c.phy[k]); }
      }
  for (int w = 0; w < W + 2; w++)
    for (int n = 0; n < NN; n++) {
      const NodeCnt& c = g_nc[(size_t)w * NN + n];
      auto put = [&](const char* m, double v) { if (v != 0) t << w - 1 << ',' << n << ",-," << m << ',' << v << '\n'; };
      put("phy_tx_us", c.txUs); put("phy_rx_us", c.rxUs); put("phy_cca_busy_us", c.busyUs); put("q_samples", c.samples);
      put("qdisc_pkts_sum", c.qdSum); put("qdisc_pkts_max", c.qdMax); put("qdisc_be_pkts_sum", c.beSum); put("qdisc_be_pkts_max", c.beMax);
      put("macq_pkts_sum", c.mqSum); put("macq_pkts_max", c.mqMax);
      put("qdisc_drop_before_enqueue", c.tcDropIn); put("qdisc_drop_after_dequeue", c.tcDropOut);
    }
}
void StaticArp(NodeContainer& nodes, NetDeviceContainer& devs, Ipv4InterfaceContainer& ips) {
  for (uint32_t i = 0; i < nodes.GetN(); i++) {
    auto ip = nodes.Get(i)->GetObject<Ipv4L3Protocol>();
    auto iface = ip->GetInterface(ip->GetInterfaceForDevice(devs.Get(i)));
    auto cache = CreateObject<ArpCache>();
    cache->SetDevice(devs.Get(i), iface);
    for (uint32_t j = 0; j < nodes.GetN(); j++) {
      if (j == i) continue;
      auto e = cache->Add(ips.GetAddress(j));
      e->SetMacAddress(Mac48Address::ConvertFrom(devs.Get(j)->GetAddress()));
      e->MarkPermanent();
    }
    iface->SetArpCache(cache);
  }
}
}  // namespace

int main(int argc, char** argv) {
  CommandLine cmd(__FILE__);
#define ARG(n) cmd.AddValue(#n, #n, C.n)
  ARG(policy); ARG(lossSR); ARG(lossRD); ARG(lossSD); ARG(lossSX); ARG(lossSY); ARG(lossRX); ARG(lossRY); ARG(lossDX); ARG(lossDY); ARG(lossXY); ARG(wallLoss);
  ARG(accessDist); ARG(backhaulDist); ARG(rate); ARG(relayMbps); ARG(externalMbps); ARG(txPower); ARG(width); ARG(mcs); ARG(eventStartMs); ARG(eventDurationMs);
  ARG(suppressReport); ARG(suppressEcho); ARG(suppressTelemetry); ARG(queue); ARG(rateManager); ARG(out); ARG(pcap); ARG(eventLog); ARG(blankRdMs); ARG(blankRdDurMs); ARG(run);
#undef ARG
  cmd.Parse(argc, argv);
  NS_ABORT_MSG_IF((C.width != 80 && C.width != 40) || (C.queue != "fqcodel" && C.queue != "fifo") || (C.rateManager != "constant" && C.rateManager != "minstrel") ||
                      !(C.rate > 0) || C.relayMbps < 0 || C.externalMbps < 0 || !C.run || C.mcs > 11, "invalid parameters");

  RngSeedManager::SetSeed(13122026);
  RngSeedManager::SetRun(C.run);
  NodeContainer nodes;
  nodes.Create(NN);
  MobilityHelper mob;
  auto pos = CreateObject<ListPositionAllocator>();
  pos->Add(Vector(-C.accessDist, 0, 1.5)); pos->Add(Vector(0, 0, 1.5)); pos->Add(Vector(C.backhaulDist, 0, 1.5));
  pos->Add(Vector(C.backhaulDist, 3, 1.5)); pos->Add(Vector(C.backhaulDist, 5, 1.5));
  mob.SetPositionAllocator(pos);
  mob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
  mob.Install(nodes);
  auto matrix = CreateObject<MatrixPropagationLossModel>();
  matrix->SetDefaultLoss(1000);  // every pair is set below
  Ptr<MobilityModel> m[NN];
  for (int i = 0; i < NN; i++) m[i] = nodes.Get(i)->GetObject<MobilityModel>();
  const struct { int a, b; double v; } pairs[] = {{0, 1, C.lossSR}, {1, 2, C.lossRD}, {0, 2, C.lossSD}, {0, 3, C.lossSX}, {0, 4, C.lossSY},
                                                  {1, 3, C.lossRX}, {1, 4, C.lossRY}, {2, 3, C.lossDX}, {2, 4, C.lossDY}, {3, 4, C.lossXY}};
  for (const auto& p : pairs) matrix->SetLoss(m[p.a], m[p.b], p.v, true);

  auto channel = CreateObject<YansWifiChannel>();
  channel->SetPropagationLossModel(matrix);
  channel->SetPropagationDelayModel(CreateObject<ConstantSpeedPropagationDelayModel>());
  YansWifiPhyHelper phy;
  phy.SetChannel(channel);
  phy.Set("ChannelSettings", StringValue(C.width == 80 ? "{42, 80, BAND_5GHZ, 0}" : "{38, 40, BAND_5GHZ, 0}"));
  phy.Set("TxPowerStart", DoubleValue(C.txPower));
  phy.Set("TxPowerEnd", DoubleValue(C.txPower));
  phy.Set("RxNoiseFigure", DoubleValue(7));
  WifiMacHelper mac;
  mac.SetType("ns3::AdhocWifiMac");
  // Install order S,R,D,X,Y fixes MAC addresses 01..05. Competing nodes always use the constant manager.
  WifiHelper main_, fixed;
  main_.SetStandard(WIFI_STANDARD_80211ax);
  fixed.SetStandard(WIFI_STANDARD_80211ax);
  const std::string mode = "HeMcs" + std::to_string(C.mcs);
  if (C.rateManager == "constant") main_.SetRemoteStationManager("ns3::ConstantRateWifiManager", "DataMode", StringValue(mode), "ControlMode", StringValue("OfdmRate6Mbps"));
  else main_.SetRemoteStationManager("ns3::MinstrelHtWifiManager");
  fixed.SetRemoteStationManager("ns3::ConstantRateWifiManager", "DataMode", StringValue(mode), "ControlMode", StringValue("OfdmRate6Mbps"));
  NetDeviceContainer devices = main_.Install(phy, mac, NodeContainer(nodes.Get(0), nodes.Get(1), nodes.Get(2)));
  devices.Add(fixed.Install(phy, mac, NodeContainer(nodes.Get(3), nodes.Get(4))));

  // Stable stream block per role, so adding or silencing X/Y cannot shift S/R/D draws.
  const int64_t base[NN] = {1000, 2000, 3000, 4000, 5000};
  for (int i = 0; i < NN; i++) NS_ABORT_MSG_IF(WifiHelper::AssignStreams(NetDeviceContainer(devices.Get(i)), base[i]) >= 500, "stream block overflow");
  if (!C.pcap.empty()) { phy.SetPcapDataLinkType(WifiPhyHelper::DLT_IEEE802_11_RADIO); phy.EnablePcap(C.pcap, devices, true); }

  InternetStackHelper stack;
  stack.Install(nodes);
  for (int i = 0; i < NN; i++) NS_ABORT_MSG_IF(stack.AssignStreams(NodeContainer(nodes.Get(i)), base[i] + 500) >= 500, "stream block overflow");
  if (C.queue == "fifo") {  // same root and child count as the default, FIFO children; must precede address assignment
    TrafficControlHelper tch;
    const uint16_t root = tch.SetRootQueueDisc("ns3::MqQueueDisc");
    auto cls = tch.AddQueueDiscClasses(root, 4, "ns3::QueueDiscClass");
    tch.AddChildQueueDiscs(root, cls, "ns3::FifoQueueDisc", "MaxSize", StringValue("10240p"));
    tch.Install(devices);
  }
  Ipv4AddressHelper addresses;
  addresses.SetBase("10.9.0.0", "255.255.255.0");
  auto ips = addresses.Assign(devices);
  StaticArp(nodes, devices, ips);

  std::ostringstream tree;
  for (int i = 0; i < NN; i++) {
    auto dev = DynamicCast<WifiNetDevice>(devices.Get(i));
    g_phy[i] = dev->GetPhy();
    g_mq[i] = dev->GetMac()->GetTxopQueue(AC_BE);
    g_root[i] = nodes.Get(i)->GetObject<TrafficControlLayer>()->GetRootQueueDiscOnDevice(dev);
    NS_ABORT_MSG_IF(!g_root[i] || g_root[i]->GetInstanceTypeId().GetName() != "ns3::MqQueueDisc" || g_root[i]->GetNQueueDiscClasses() != 4, "unexpected queue tree");
    tree << (i ? "," : "") << "{\"node\":\"" << NAME[i] << "\",\"root\":\"" << g_root[i]->GetInstanceTypeId().GetName() << "\",\"children\":[";
    for (size_t c = 0; c < 4; c++) {
      auto q = g_root[i]->GetQueueDiscClass(c)->GetQueueDisc();
      std::ostringstream sz;
      sz << q->GetMaxSize();
      tree << (c ? "," : "") << "{\"ac\":" << c << ",\"type\":\"" << q->GetInstanceTypeId().GetName() << "\",\"limit\":\"" << sz.str() << "\"}";
    }
    tree << "]}";
    g_be[i] = g_root[i]->GetQueueDiscClass(AC_BE)->GetQueueDisc();
    g_root[i]->TraceConnectWithoutContext("DropBeforeEnqueue", MakeBoundCallback(&DTcIn, (uint32_t)i));
    g_root[i]->TraceConnectWithoutContext("DropAfterDequeue", MakeBoundCallback(&DTcOut, (uint32_t)i));
  }

  if (C.eventLog) {
    g_events.open(C.out + "-events.csv");
    NS_ABORT_MSG_IF(!g_events, "cannot write events");
    g_events << "t_ns,node,kind,peer,dur_ns,a,b\n" << std::setprecision(12);
  }
  auto listener = std::make_shared<RelayListener>();
  g_phy[1]->RegisterListener(listener);
  for (uint32_t i = 0; i < NN; i++) {
    const std::string d = "/NodeList/" + std::to_string(i) + "/DeviceList/0/$ns3::WifiNetDevice/";
    bool ok = true;
    ok &= Config::ConnectWithoutContextFailSafe(d + "Phy/MonitorSnifferRx", MakeBoundCallback(&DRx, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Phy/PhyRxDrop", MakeBoundCallback(&DDrop, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Phy/PhyTxPsduBegin", MakeBoundCallback(&DPsdu, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Phy/State/State", MakeBoundCallback(&DState, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Mac/AckedMpdu", MakeBoundCallback(&DAck, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Mac/NAckedMpdu", MakeBoundCallback(&DNack, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Mac/DroppedMpdu", MakeBoundCallback(&DMacDrop, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Mac/MpduResponseTimeout", MakeBoundCallback(&MpduTimeout, i));
    ok &= Config::ConnectWithoutContextFailSafe(d + "Mac/PsduResponseTimeout", MakeBoundCallback(&PsduTimeout, i));
    if (C.eventLog) ok &= Config::ConnectWithoutContextFailSafe(d + "Phy/$ns3::YansWifiPhy/SignalArrival", MakeBoundCallback(&SignalArrival, i));
    NS_ABORT_MSG_IF(!ok, "trace connection failed");
  }

  App app;
  app.Setup(nodes, ips);
  Simulator::Schedule(Seconds(1), &SampleQueues);
  Simulator::Schedule(Seconds(1), &App::Start, &app, 0);
  if (C.wallLoss > 0) {
    Simulator::Schedule(NanoSeconds(EvStart()), [&]() { matrix->SetLoss(m[1], m[2], C.wallLoss, true); });
    Simulator::Schedule(NanoSeconds(EvEnd()), [&]() { matrix->SetLoss(m[1], m[2], C.lossRD, true); });
  }
  if (C.relayMbps > 0) Simulator::Schedule(NanoSeconds(EvStart()), &App::SendRelayFlow, &app);
  if (C.externalMbps > 0) Simulator::Schedule(NanoSeconds(EvStart()), &App::SendExternal, &app);
  if (C.blankRdMs >= 0) {
    Simulator::Schedule(Seconds(1) + MicroSeconds((int64_t)(C.blankRdMs * 1000)), [&]() { matrix->SetLoss(m[1], m[2], 200, true); });
    Simulator::Schedule(Seconds(1) + MicroSeconds((int64_t)((C.blankRdMs + C.blankRdDurMs) * 1000)), [&]() {
      matrix->SetLoss(m[1], m[2], (C.wallLoss > 0 && InEvent()) ? C.wallLoss : C.lossRD, true);
    });
  }
  const int64_t simEndS = 1 + 6 * W + 2;
  Simulator::Stop(Seconds(simEndS));
  Simulator::Run();

  SaveWindows(app);
  std::ofstream o(C.out+"-control.csv");
  o<<std::setprecision(17)<<"window,rate,ratio,nack,alarm,label,all_sent,all_rx,all_50,all_100,all_200,event_sent,event_rx,event_50,event_100,event_200,source_report,next_rate,reason\n";
  for(int k=0;k<W;k++){
    const auto& a=app.w[k];
    o<<k<<','<<a.mbps<<','<<a.ratio<<','<<a.share<<','<<a.alarm<<','<<a.label;
    for(auto c:{a.all,a.event}) o<<','<<c.offered<<','<<c.delivered<<','<<c.d50<<','<<c.d100<<','<<c.d200;
    o<<','<<((a.reportArrived>=0 && a.reportArrived<=Ws(k)+5950000000LL)?a.receivedReport:-1)<<','<<6.25*a.nextUnits<<','<<a.action;
    o<<'\n';
  }
  o.close(); NS_ABORT_MSG_IF(!o,"control write failed");
  SaveDiag();
  std::ofstream meta(C.out + "-meta.json");
  meta << std::setprecision(12) << "{\"synthetic\":false,\"sim_end_s\":" << simEndS << ",\"drain_s\":2,\"test_only\":" << (C.blankRdMs >= 0 ? 1 : 0)
       << ",\"event_start_ms\":" << C.eventStartMs << ",\"event_duration_ms\":" << C.eventDurationMs << ",\"width\":" << C.width << ",\"matrix\":[";
  bool first = true;
  for (const auto& p : pairs) { meta << (first ? "" : ",") << "[\"" << NAME[p.a] << "\",\"" << NAME[p.b] << "\"," << p.v << ']'; first = false; }
  meta << "],\"queues\":[" << tree.str() << "],\"relay_flow\":[" << app.relayFlow.sent << ',' << app.relayFlow.received
       << "],\"external_flow\":[" << app.extFlow.sent << ',' << app.extFlow.received << "],\"app_bytes\":{\"report_d_r\":" << app.bytes[0]
       << ",\"report_r_s\":" << app.bytes[1] << ",\"telemetry_r_s\":" << app.bytes[2] << ",\"probe_all_hops\":" << app.bytes[3] << "},\"tx_power_dbm\":" << C.txPower << ",\"tx_modes\":{";
  first = true;
  for (const auto& kv : g_modes) { meta << (first ? "" : ",") << '"' << kv.first << "\":" << kv.second; first = false; }
  meta << "}}\n";
  Simulator::Destroy();
  return 0;
}
