// First-stage packet-level backhaul baseline; ns-3.46+ target.
// Fixed UDP pacing only. No controller results are claimed here.
#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/mobility-module.h"
#include "ns3/wifi-module.h"
#include "ns3/applications-module.h"
#include "ns3/flow-monitor-module.h"
#include <iostream>
#include <iomanip>
using namespace ns3;

int main(int argc, char** argv) {
  double distance = 9, offered = 100, competing = 100, duration = 40;
  uint32_t seed = 1, run = 1;
  CommandLine cmd;
  cmd.AddValue("distance", "Root-relay separation (m)", distance);
  cmd.AddValue("offered", "Main UDP offered rate (Mbps)", offered);
  cmd.AddValue("competing", "Contending UDP offered rate (Mbps; zero disables)", competing);
  cmd.AddValue("duration", "Traffic duration (seconds)", duration);
  cmd.AddValue("seed", "RNG seed", seed);
  cmd.AddValue("run", "RNG run", run);
  cmd.Parse(argc, argv);
  NS_ABORT_MSG_IF(distance <= 0 || offered <= 0 || competing < 0 || duration < 12,
                  "Invalid parameters");
  RngSeedManager::SetSeed(seed);
  RngSeedManager::SetRun(run);
  // 0=root, 1=relay, 2=client, 3=competing sender.
  NodeContainer nodes;
  nodes.Create(4);
  MobilityHelper mobility;
  Ptr<ListPositionAllocator> positions = CreateObject<ListPositionAllocator>();
  positions->Add(Vector(0,0,0));
  positions->Add(Vector(distance,0,0));
  positions->Add(Vector(distance+3,0,0));
  positions->Add(Vector(0,4,0));
  mobility.SetPositionAllocator(positions);
  mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
  mobility.Install(nodes);
  // One shared 5 GHz channel; fixed IP forwarding models a relay path,
  // not vendor-specific mesh routing or separate fronthaul/backhaul radios.
  YansWifiChannelHelper channel;
  channel.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");
  channel.AddPropagationLoss("ns3::LogDistancePropagationLossModel",
      "Exponent", DoubleValue(3.0), "ReferenceLoss", DoubleValue(46.7));
  YansWifiPhyHelper phy;
  phy.SetChannel(channel.Create());
  phy.Set("ChannelSettings", StringValue("{0, 80, BAND_5GHZ, 0}"));
  WifiHelper wifi;
  wifi.SetStandard(WIFI_STANDARD_80211ax);
  wifi.SetRemoteStationManager("ns3::IdealWifiManager");
  WifiMacHelper mac;
  mac.SetType("ns3::AdhocWifiMac");
  NetDeviceContainer devices = wifi.Install(phy, mac, nodes);
  wifi.AssignStreams(devices, 10);
  InternetStackHelper internet;
  internet.Install(nodes);
  Ipv4AddressHelper address;
  address.SetBase("10.0.0.0", "255.255.255.0");
  auto ips = address.Assign(devices);
  Ipv4StaticRoutingHelper staticRouting;
  auto clientIp = nodes.Get(2)->GetObject<Ipv4>();
  auto rootIp = nodes.Get(0)->GetObject<Ipv4>();
  auto relayIp = nodes.Get(1)->GetObject<Ipv4>();
  uint32_t ci = clientIp->GetInterfaceForDevice(devices.Get(2));
  uint32_t ri = rootIp->GetInterfaceForDevice(devices.Get(0));
  uint32_t mi = relayIp->GetInterfaceForDevice(devices.Get(1));
  relayIp->SetForwarding(mi, true);
  staticRouting.GetStaticRouting(clientIp)->AddHostRouteTo(
      ips.GetAddress(0), ips.GetAddress(1), ci);
  staticRouting.GetStaticRouting(rootIp)->AddHostRouteTo(
      ips.GetAddress(2), ips.GetAddress(1), ri);
  const double start = 2.0, stop = start + duration, drain = 5.0;
  auto installFlow = [&](uint32_t sender, uint16_t port, double rate,
                         double begin, double end) -> Ptr<PacketSink> {
    PacketSinkHelper sink("ns3::UdpSocketFactory",
                         InetSocketAddress(Ipv4Address::GetAny(), port));
    auto sinks = sink.Install(nodes.Get(0));
    sinks.Start(Seconds(0));
    sinks.Stop(Seconds(stop+drain));
    OnOffHelper source("ns3::UdpSocketFactory",
                       InetSocketAddress(ips.GetAddress(0), port));
    source.SetConstantRate(DataRate(static_cast<uint64_t>(rate*1e6)), 1200);
    auto sources = source.Install(nodes.Get(sender));
    sources.Start(Seconds(begin));
    sources.Stop(Seconds(end));
    return DynamicCast<PacketSink>(sinks.Get(0));
  };
  auto sink = installFlow(2, 9000, offered, start, stop);
  if (competing > 0)
    installFlow(3, 9001, competing, start+duration/3, start+2*duration/3);
  FlowMonitorHelper helper;
  auto monitor = helper.InstallAll();
  Simulator::Stop(Seconds(stop+drain));
  Simulator::Run();
  monitor->CheckForLostPackets();
  auto classifier = DynamicCast<Ipv4FlowClassifier>(helper.GetClassifier());
  std::cout << "run,distance_m,offered_mbps,competing_mbps,tx_packets,rx_packets,"
               "loss_pct,goodput_mbps,mean_one_way_delay_ms\n";
  bool found = false;
  for (const auto& entry : monitor->GetFlowStats()) {
    auto tuple = classifier->FindFlow(entry.first);
    if (tuple.destinationPort != 9000 || tuple.sourceAddress != ips.GetAddress(2))
      continue;
    const auto& s = entry.second;
    NS_ABORT_MSG_IF(s.txPackets == 0 || s.rxPackets > s.txPackets,
                    "Invalid primary-flow counters");
    double loss = 100.0 * (s.txPackets-s.rxPackets)/s.txPackets;
    double goodput = sink->GetTotalRx()*8.0/(duration*1e6);
    std::cout << std::fixed << std::setprecision(6)
      << run << ',' << distance << ',' << offered << ',' << competing << ','
      << s.txPackets << ',' << s.rxPackets << ',' << loss << ',' << goodput << ',';
    if (s.rxPackets) std::cout << 1000.0*s.delaySum.GetSeconds()/s.rxPackets;
    else std::cout << "NA";
    std::cout << '\n';
    found = true;
  }
  NS_ABORT_MSG_IF(!found, "Primary flow missing");
  monitor->SerializeToXmlFile("backhaul-flowmon.xml", true, true);
  Simulator::Destroy();
  return 0;
}
