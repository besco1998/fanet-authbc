// authbc-links-mixed.cc — the MIXED SWARM scenario (work package B of
// docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md, 2026-11-30): a copy of authbc-links-audit.cc that adds
// ONE thing, two classes of station. Nodes 0 … nHeavy−1 send heavyFrameSize bytes at
// heavyFramesPerSec with the jittered source and a jitter of heavyJitterMs; every other node is as
// in the audit twin. With nHeavy = 0 (the default) it is the audit twin line for line, so at its
// defaults it reproduces authbc-links.cc bit for bit (gate: ns3/verify_mixed_twin.py).
//   --nHeavy=k --heavyFrameSize=B --heavyFramesPerSec=f --heavyJitterMs=j   (all need txJitterMs > 0)
// What follows is the audit twin's header, unchanged.
// authbc-links-audit.cc — AUDIT TWIN of authbc-links.cc (task of 2026-11-17, work package B:
// docs/audits/*_ns3_implementation_audit.md). authbc-links.cc produced frozen results and is not
// touched. This copy keeps every line of it and only ADDS traces, each behind its own option and
// all off by default, so that at its defaults it reproduces authbc-links.cc bit for bit (the gate
// is checked before any audit run). A trace sink observes; it changes nothing in the simulation.
//   --traceMac        <out>_mac.csv: each frame's MAC enqueue (E), PHY TX begin (B) and end (F),
//                     every backoff draw (K): kind,node,uid,t_ns,value
//   --traceRx=1|2     <out>_rx.csv: 1 = every reception that ends in error (ERR) or is dropped
//                     (DROP, with its reason); 2 = also every OK end and the received signal
//                     and noise of every frame the PHY delivers (PWR) — for short runs
//   --traceStateNode  <out>_state.csv: one station's PHY state timeline (start, duration, state)
//   --traceAllRx      <out>_allrx.csv: every application reception, with source and sequence
//   --constants       <out>_constants.csv: MAC/PHY constants read back from the live objects
//   --sizePattern=a,b,…  frame sizes in bytes, cycled frame by frame (key/dependent frames)
//   --burst=n         n frames handed to the MAC together at each instant (fragments of a unit)
//   --rxPowerDbm=x    every link received at x dBm (FixedRssLossModel after the usual loss)
//   --nakagamiM=m     Nakagami-m fading after all of that: a fresh draw per frame and link,
//                     mean power unchanged (m = 1: Rayleigh); 0 = off (C5, setting D2)
//   (the last three need the jittered source; at their defaults nothing changes)
//   Added for work package F of docs/prompts/NEXT_PHASE_PROMPT.md (2026-11-20), all off by default:
//   --captureMarginDb=x  ns-3's SimpleFrameCaptureModel at margin x dB (< 0 = none, the default)
//   --perPair         <out>_pairs.csv (receptions per source × receiver) and <out>_positions.csv;
//                     needs the jittered source
//   --placementOnly   write <out>_positions.csv and stop: the placement a seed's run will use
//   --txPowerDbm=x    every node's transmit power (0 = ns-3's default)
//   --outlierM=d      node 0 moved to (d, 0) after the usual placement (no random stream moves)
//   Added for work package H (2026-11-20), both off by default:
//   --cwMinList=a,b,…  CWmin per node, cycled (the hardware-matched windows)
//   --slotUs=x        every PHY's slot after install; DIFS = SIFS + 2x follows (ns-3 reads it live)
//   Added for the pooled every-sender statistic (Mohamed, 2026-11-21; predictions/UF2.md), off by default:
//   --positionsFile=p  each node moved to the position p gives (a --placementOnly file), after the
//                     usual placement: one placement over many run seeds, and no random stream moves
//
// (The text below is authbc-links.cc's, unchanged.)
// authbc-links.cc — the published scenario (authbc-delay.cc) with three options, absent by
// default: --standard and --dataMode (revision A11: 802.11p and other PHY rates), and
// --traceLinks (revision A10: every frame of K source->receiver pairs, received or not, for the
// stream-signing schemes evaluated on their traces). At its defaults it must reproduce the
// published runs bit for bit; tests/test_links_scenario.py records that check.
//
// (The text below is authbc-delay.cc's, unchanged.)
// authbc-delay.cc — AUTHBC delivery-delay scenario (item D3, and the direct test of C1).
//
// WHY THIS EXISTS. `models.energy.freshness_delay_s` predicts D(b) = fill + airtime + M/M/1
// queueing and has **no DCF channel-access term**: the wait for a contended medium is simply not
// modelled (docs/OPEN_ITEMS C1). The thesis says D(b) is therefore "a lower bound, credible only
// at low U" — a claim that was never tested. This scenario tests it.
//
// It differs from authbc-sat.cc in the one way that matters: the senders are **NOT saturated**.
// Saturation is right for a Bianchi throughput comparison and useless for delay, because an
// always-backlogged queue makes queueing delay diverge by construction. Here each node offers a
// specified load, so the channel runs at a chosen utilisation U and the measured delay is what a
// real deployment at that U would see.
//
// MEASUREMENT. Each frame is timestamped when the application hands it to the socket — i.e. on
// entering the MAC queue — and the delay is read at the receiving sink. So the measured quantity
// is exactly queueing + channel access + airtime + propagation, which is what D(b) claims to
// bound. Delivered fraction is reported alongside, because broadcast has no ARQ and a saturated
// channel loses frames rather than delaying them.
//
// Broadcast only: that is the AUTHBC traffic pattern (docs/02 §6a), and unicast ARQ would conflate
// retransmission with access delay.

#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include <cmath>
#include "ns3/mobility-module.h"
#include "ns3/network-module.h"
#include "ns3/packet-socket-address.h"
#include "ns3/packet-socket-helper.h"
#include "ns3/wifi-module.h"
#include "ns3/wifi-utils.h"

#include <algorithm>
#include <deque>
#include <fstream>
#include <iomanip>
#include <map>
#include <numeric>
#include <sstream>
#include <vector>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE("AuthbcLinksAudit");

// Per-frame send times, keyed by packet UID. NS-3 preserves the UID across the copies broadcast
// delivers, so one TX maps to many RX and each receiver's delay is recorded independently.
static std::map<uint64_t, double> g_txTime;
static std::vector<double> g_delays;      // seconds, one entry per (frame, receiver)
static uint64_t g_txCount = 0;
static uint64_t g_rxCount = 0;
// Per-source counts, filled only when --perNode is given (a diagnostic: WHICH nodes lose frames).
static std::map<uint64_t, uint32_t> g_srcOf;      // packet UID -> source node
static std::vector<uint64_t> g_txBySrc;
static std::vector<uint64_t> g_rxBySrc;           // receptions of that source's frames, all sinks
static std::vector<std::vector<uint64_t>> g_pairRx;  // --perPair: [source][receiver] receptions

// --traceLinks: per (source, receiver) pair, its source's frames in order, got or not.
static std::vector<std::pair<uint32_t, uint32_t>> g_tracePairs;
static std::map<uint64_t, std::vector<std::pair<uint32_t, uint32_t>>> g_traceSlot;  // uid -> (pair, pos)
static std::vector<std::vector<uint8_t>> g_traceGot;
static std::vector<std::vector<double>> g_traceSent;

// ---- audit traces (authbc-links-audit.cc only); every stream is opened only by its option ----
static std::ofstream g_macOut;
static std::ofstream g_rxOut;
static std::ofstream g_stateOut;
static std::ofstream g_allRxOut;
static bool g_seqOn = false;                       // --traceAllRx: number each source's frames
static std::vector<uint32_t> g_sizePattern;       // --sizePattern: sizes cycled per frame
static uint32_t g_burst = 1;                      // --burst: frames per instant
static std::map<uint64_t, uint32_t> g_seqOf;       // uid -> that source's sequence number
static std::vector<uint32_t> g_nextSeq;

static int64_t NowNs() { return Simulator::Now().GetNanoSeconds(); }

void
AuditMacEnqueue(uint32_t node, Ptr<const Packet> p)
{
    g_macOut << "E," << node << "," << p->GetUid() << "," << NowNs() << ",\n";
}

void
AuditPhyTxBegin(uint32_t node, Ptr<const Packet> p, double)
{
    g_macOut << "B," << node << "," << p->GetUid() << "," << NowNs() << ",\n";
}

void
AuditPhyTxEnd(uint32_t node, Ptr<const Packet> p)
{
    g_macOut << "F," << node << "," << p->GetUid() << "," << NowNs() << ",\n";
}

void
AuditBackoff(uint32_t node, uint32_t value, uint8_t)
{
    g_macOut << "K," << node << ",," << NowNs() << "," << value << "\n";
}

void
AuditRxOk(uint32_t node, Ptr<const Packet> p, double snr, WifiMode, WifiPreamble)
{
    g_rxOut << "OK," << node << "," << p->GetUid() << "," << NowNs() << "," << snr << "\n";
}

void
AuditRxError(uint32_t node, Ptr<const Packet> p, double snr)
{
    g_rxOut << "ERR," << node << "," << p->GetUid() << "," << NowNs() << "," << snr << "\n";
}

void
AuditRxDrop(uint32_t node, Ptr<const Packet> p, WifiPhyRxfailureReason reason)
{
    g_rxOut << "DROP," << node << "," << (p ? p->GetUid() : 0) << "," << NowNs() << ","
            << static_cast<int>(reason) << "\n";
}

void
AuditSniff(uint32_t node, Ptr<const Packet> p, uint16_t, WifiTxVector tv, MpduInfo,
           SignalNoiseDbm sn, uint16_t)
{
    g_rxOut << "PWR," << node << "," << p->GetUid() << "," << NowNs() << "," << sn.signal << ";"
            << sn.noise << ";" << tv.GetMode().GetUniqueName() << ";"
            << static_cast<int>(tv.GetPreambleType()) << "\n";
}

void
AuditPhyState(Time start, Time duration, WifiPhyState state)
{
    g_stateOut << start.GetNanoSeconds() << "," << duration.GetNanoSeconds() << ","
               << static_cast<int>(state) << "\n";
}

void
TraceSend(uint32_t node, uint64_t uid)
{
    for (uint32_t k = 0; k < g_tracePairs.size(); ++k)
        if (g_tracePairs[k].first == node)
        {
            g_traceSlot[uid].push_back({k, static_cast<uint32_t>(g_traceGot[k].size())});
            g_traceGot[k].push_back(0);
            g_traceSent[k].push_back(Simulator::Now().GetSeconds());
        }
}

void
TraceReceive(uint32_t rx, uint64_t uid)
{
    auto it = g_traceSlot.find(uid);
    if (it == g_traceSlot.end()) return;
    for (const auto& [k, pos] : it->second)
        if (g_tracePairs[k].second == rx) g_traceGot[k][pos] = 1;
}

void
AppTxTrace(Ptr<const Packet> p)
{
    g_txTime[p->GetUid()] = Simulator::Now().GetSeconds();
    ++g_txCount;
}

// Bound variant of AppTxTrace: the same bookkeeping, plus which node sent the frame.
void
AppTxTraceFrom(uint32_t node, Ptr<const Packet> p)
{
    AppTxTrace(p);
    g_srcOf[p->GetUid()] = node;
    ++g_txBySrc[node];
    if (g_seqOn) g_seqOf[p->GetUid()] = g_nextSeq[node]++;
    if (!g_tracePairs.empty()) TraceSend(node, p->GetUid());
}

void
SinkRxTraceAt(uint32_t rx, Ptr<const Packet> p, const Address& a)
{
    TraceReceive(rx, p->GetUid());
}

void
AuditAllRx(uint32_t rx, Ptr<const Packet> p, const Address&)
{
    auto src = g_srcOf.find(p->GetUid());
    auto seq = g_seqOf.find(p->GetUid());
    if (src != g_srcOf.end() && seq != g_seqOf.end())
        g_allRxOut << rx << "," << src->second << "," << seq->second << "," << NowNs() << "\n";
}

// --perPair: receptions by (source, receiver). Bound per sink; reads the source map only.
void
PairRx(uint32_t rx, Ptr<const Packet> p, const Address&)
{
    auto src = g_srcOf.find(p->GetUid());
    if (src != g_srcOf.end()) ++g_pairRx[src->second][rx];
}

void
SinkRxTrace(Ptr<const Packet> p, const Address&)
{
    auto it = g_txTime.find(p->GetUid());
    if (it != g_txTime.end())
    {
        g_delays.push_back(Simulator::Now().GetSeconds() - it->second);
        ++g_rxCount;
        auto src = g_srcOf.find(p->GetUid());
        if (src != g_srcOf.end()) ++g_rxBySrc[src->second];
    }
}

static double
Percentile(std::vector<double>& v, double q)
{
    if (v.empty()) return 0.0;
    std::sort(v.begin(), v.end());
    const double pos = q * (static_cast<double>(v.size()) - 1.0);
    const size_t lo = static_cast<size_t>(std::floor(pos));
    const size_t hi = static_cast<size_t>(std::ceil(pos));
    return (lo == hi) ? v[lo] : v[lo] + (pos - lo) * (v[hi] - v[lo]);
}

// A periodic source whose every frame is delayed by its own small random amount.
//
// WHY THIS EXISTS (direct N_max search, 2026-10-06). The default OnOff source is strictly periodic
// and is de-synchronised only by one start offset per node, so two nodes' relative phase is FROZEN
// for the whole run. ns-3 raises CCA-busy only at the end of its 4 us preamble-detection period
// (WifiPhy::GetPreambleDetectionDuration), so two nodes whose phases fall within 4 us of each
// other both see an idle medium and collide — and with frozen phases they do so in EVERY period.
// Real senders are not phase-locked to the microsecond: an OS timer jitters by far more than
// 4 us. This source keeps the mean rate exactly and moves each frame by U(0, jitter) from its
// place on the node's own grid, so that the two readings can be compared: whether frozen phases
// change the 30-seed mean or only its spread is a measurement, recorded with its prediction in
// predictions/NMAX_DIRECT_EXPECTATIONS.md.
//
// It is used ONLY when --txJitterMs > 0; the default path is untouched and bit-identical.
class JitteredPeriodicSource : public Application
{
  public:
    JitteredPeriodicSource(Address dest, Time period, Time jitter, uint32_t pktSize,
                           uint32_t node)
        : m_dest(dest), m_period(period), m_jitter(jitter), m_pktSize(pktSize), m_node(node)
    {
        m_rand = CreateObject<UniformRandomVariable>();
    }

  private:
    void StartApplication() override
    {
        m_socket = Socket::CreateSocket(GetNode(), PacketSocketFactory::GetTypeId());
        m_socket->Bind();
        m_socket->Connect(m_dest);
        // First frame one period after start, as OnOff does at a constant rate.
        m_tick = Simulator::Schedule(m_period, &JitteredPeriodicSource::Tick, this);
    }

    void StopApplication() override
    {
        Simulator::Cancel(m_tick);
        for (auto& e : m_pending) Simulator::Cancel(e);
        m_pending.clear();
    }

    // The grid itself never moves: jitter is added to each frame, not accumulated into the phase.
    void Tick()
    {
        const Time extra = Seconds(m_rand->GetValue(0.0, m_jitter.GetSeconds()));
        m_pending.push_back(Simulator::Schedule(extra, &JitteredPeriodicSource::Send, this));
        m_tick = Simulator::Schedule(m_period, &JitteredPeriodicSource::Tick, this);
    }

    void Send()
    {
        m_pending.pop_front();          // jitter <= period, so frames leave in grid order
        if (!g_sizePattern.empty()) m_pktSize = g_sizePattern[m_count++ % g_sizePattern.size()];
        Ptr<Packet> p = Create<Packet>(m_pktSize);
        AppTxTraceFrom(m_node, p);
        m_socket->Send(p);
        for (uint32_t k = 1; k < g_burst; ++k)      // the rest of the unit, at the same instant
        {
            if (!g_sizePattern.empty())
                m_pktSize = g_sizePattern[m_count++ % g_sizePattern.size()];
            Ptr<Packet> q = Create<Packet>(m_pktSize);
            AppTxTraceFrom(m_node, q);
            m_socket->Send(q);
        }
    }

    Address m_dest;
    Time m_period;
    Time m_jitter;
    uint32_t m_pktSize;
    uint32_t m_count = 0;                           // frames sent, for --sizePattern
    uint32_t m_node;
    Ptr<UniformRandomVariable> m_rand;
    Ptr<Socket> m_socket;
    EventId m_tick;
    std::deque<EventId> m_pending;
};

int
main(int argc, char* argv[])
{
    uint32_t nNodes = 50;
    uint32_t frameSize = 288;     // the optimized frame: H_f 44 + g_a 64 + 4x45 (docs/02 §7a)
    double simTime = 20.0;
    uint32_t seed = 1;
    std::string outPrefix = "ns3_delay";
    double framesPerSec = 5.0;    // per node: Lambda/b = 20/4 at the reference operating point
    double txJitterMs = 0.0;      // 0 = the published strictly periodic source (see above)
    bool perNode = false;         // also write <outPrefix>_nodes.csv: delivery per SOURCE node
    // Phase sweep. Each node's period is stretched by its own factor drawn from U(-s, +s) ppm, so
    // every pair of nodes drifts through every relative phase during the run and one run
    // time-averages what would otherwise take many frozen-phase seeds. Each node stays strictly
    // periodic (one frame per period of its own); only the relative phases move. Real crystals
    // do the same thing at 20-50 ppm, a hundred times more slowly.
    double txSkewPpm = 0.0;
    // Contention window. 0 leaves the standard's value (CWmin = 15 for 802.11a) and the scenario
    // exactly as published. Any other value tests the derivation of docs/02 §6g, which says
    // how the capacity must move when the window is widened.
    uint32_t cwMin = 0;
    std::string standard = "80211a";       // 80211p: 10 MHz channels, the 802.11p PHY (A11);
                                           // 80211b: 2.4 GHz DSSS (W1b, the 2.4 GHz campaign)
    std::string dataMode = "OfdmRate6Mbps";
    uint32_t traceLinks = 0;
    // Geometry. Both at 0 leave the scenario exactly as published: every node at one point,
    // equal received power, so no frame is ever captured. radiusM > 0 places the nodes
    // uniformly in a disc of that radius, and pathLossExp > 0 makes received power fall with
    // distance (2 = free space). A receiver then keeps the strongest of the frames that start
    // together if it is strong enough: the capture the published scenario excludes.
    double radiusM = 0.0;
    double pathLossExp = 0.0;
    // audit traces, all off by default
    bool traceMac = false;
    uint32_t traceRx = 0;
    int32_t traceStateNode = -1;
    bool traceAllRx = false;
    bool constants = false;
    std::string sizePattern;
    uint32_t burst = 1;
    double rxPowerDbm = 0.0;                        // 0 = the usual loss (an rx power is < 0 dBm)
    double nakagamiM = 0.0;                         // 0 = no fading
    // Capture and geometry (work package F, 2026-11-20). All off by default.
    double captureMarginDb = -1.0;                  // < 0 = no frame-capture model
    bool perPair = false;                           // <outPrefix>_pairs.csv
    bool placementOnly = false;                     // write positions and stop
    double txPowerDbm = 0.0;                        // 0 = ns-3's default power
    double outlierM = 0.0;                          // > 0: node 0 moved to (outlierM, 0)
    std::string positionsFile;                      // non-empty: positions read from this file
    // The hardware-matched configuration (work package H, 2026-11-20). Both off by default.
    std::string cwMinList;                          // CWmin per node, cycled, e.g. 3,3,50,5
    double slotUs = 0.0;                            // > 0: every PHY's slot (DIFS = SIFS + 2 slot)
    // The mixed swarm (work package B, 2026-11-30). nHeavy = 0: off, the audit twin exactly.
    uint32_t nHeavy = 0;
    uint32_t heavyFrameSize = 0;
    double heavyFramesPerSec = 0.0;
    double heavyJitterMs = 0.0;

    CommandLine cmd(__FILE__);
    cmd.AddValue("nNodes", "number of nodes in the collision domain", nNodes);
    cmd.AddValue("frameSize", "MAC payload bytes", frameSize);
    cmd.AddValue("simTime", "simulated seconds", simTime);
    cmd.AddValue("seed", "RNG run number", seed);
    cmd.AddValue("outPrefix", "output file prefix", outPrefix);
    cmd.AddValue("framesPerSec", "per-node offered frame rate (Lambda/b)", framesPerSec);
    cmd.AddValue("txJitterMs",
                 "per-frame uniform send jitter in ms, at most one period; 0 = strictly periodic",
                 txJitterMs);
    cmd.AddValue("perNode", "also write per-source delivery to <outPrefix>_nodes.csv", perNode);
    cmd.AddValue("txSkewPpm",
                 "per-node period offset drawn from U(-x, +x) ppm (needs txJitterMs > 0)",
                 txSkewPpm);
    cmd.AddValue("cwMin", "minimum contention window; 0 = the standard's (default)", cwMin);
    cmd.AddValue("standard", "80211a (default), 80211p or 80211b", standard);
    cmd.AddValue("dataMode", "PHY mode of every frame (default OfdmRate6Mbps)", dataMode);
    cmd.AddValue("traceLinks", "source->receiver pairs whose every frame is traced", traceLinks);
    cmd.AddValue("radiusM", "disc radius in m for uniform placement; 0 = one point (default)",
                 radiusM);
    cmd.AddValue("pathLossExp", "log-distance path-loss exponent; 0 = equal power (default)",
                 pathLossExp);
    cmd.AddValue("traceMac", "audit: per-frame enqueue/TX begin/TX end and backoff draws",
                 traceMac);
    cmd.AddValue("traceRx", "audit: 1 = receptions ending in error and drops; 2 = also OK and power",
                 traceRx);
    cmd.AddValue("traceStateNode", "audit: PHY state timeline of this node; -1 = none",
                 traceStateNode);
    cmd.AddValue("traceAllRx", "audit: every application reception with source and sequence",
                 traceAllRx);
    cmd.AddValue("constants", "audit: write the live MAC/PHY constants", constants);
    cmd.AddValue("sizePattern", "frame sizes cycled frame by frame, e.g. 173,158", sizePattern);
    cmd.AddValue("burst", "frames handed to the MAC together at each instant", burst);
    cmd.AddValue("rxPowerDbm", "fixed received power on every link, dBm; 0 = usual loss",
                 rxPowerDbm);
    cmd.AddValue("nakagamiM", "Nakagami-m fading per frame and link after the loss; 0 = off",
                 nakagamiM);
    cmd.AddValue("captureMarginDb", "SimpleFrameCaptureModel margin in dB; < 0 = none (default)",
                 captureMarginDb);
    cmd.AddValue("perPair", "also write receptions per (source, receiver) to <outPrefix>_pairs.csv",
                 perPair);
    cmd.AddValue("placementOnly", "write <outPrefix>_positions.csv and stop (needs radiusM > 0)",
                 placementOnly);
    cmd.AddValue("txPowerDbm", "transmit power of every node in dBm; 0 = ns-3's default",
                 txPowerDbm);
    cmd.AddValue("outlierM", "move node 0 to (outlierM, 0) after placement; 0 = off", outlierM);
    cmd.AddValue("positionsFile",
                 "move every node to the position this node,x_m,y_m file gives; empty = off",
                 positionsFile);
    cmd.AddValue("cwMinList", "CWmin per node, cycled (e.g. 3,3,50,5); empty = off", cwMinList);
    cmd.AddValue("slotUs", "slot of every PHY in us, set after install; 0 = the standard's",
                 slotUs);
    cmd.AddValue("nHeavy", "mixed swarm: nodes 0..nHeavy-1 are the heavy class (0 = off)", nHeavy);
    cmd.AddValue("heavyFrameSize", "mixed swarm: the heavy class's MAC payload bytes",
                 heavyFrameSize);
    cmd.AddValue("heavyFramesPerSec", "mixed swarm: the heavy class's frame rate",
                 heavyFramesPerSec);
    cmd.AddValue("heavyJitterMs", "mixed swarm: the heavy class's jitter (one of its periods)",
                 heavyJitterMs);
    cmd.Parse(argc, argv);
    NS_ABORT_MSG_IF(nHeavy > 0 && (txJitterMs <= 0.0 || heavyFrameSize == 0 ||
                                   heavyFramesPerSec <= 0.0 || heavyJitterMs <= 0.0 ||
                                   heavyJitterMs * 1e-3 > 1.0 / heavyFramesPerSec ||
                                   nHeavy > nNodes || !sizePattern.empty() || burst != 1),
                    "nHeavy needs txJitterMs > 0, heavyFrameSize, heavyFramesPerSec, "
                    "heavyJitterMs in (0, one heavy period], nHeavy <= nNodes, no sizePattern/burst");
    NS_ABORT_MSG_IF(traceAllRx && txJitterMs <= 0.0,
                    "traceAllRx numbers frames at the jittered source: needs txJitterMs > 0");
    NS_ABORT_MSG_IF((!sizePattern.empty() || burst != 1) && txJitterMs <= 0.0,
                    "sizePattern and burst act on the jittered source: need txJitterMs > 0");
    NS_ABORT_MSG_IF(burst < 1 || rxPowerDbm > 0.0, "burst >= 1; rxPowerDbm < 0 (or 0 = off)");
    NS_ABORT_MSG_IF(nakagamiM < 0.0, "nakagamiM >= 0 (0 = off)");
    NS_ABORT_MSG_IF(perPair && txJitterMs <= 0.0,
                    "perPair counts by source at the jittered source: needs txJitterMs > 0");
    NS_ABORT_MSG_IF((placementOnly || outlierM > 0.0) && radiusM <= 0.0,
                    "placementOnly and outlierM act on the disc: need radiusM > 0");
    NS_ABORT_MSG_IF(outlierM < 0.0, "outlierM >= 0 (0 = off)");
    NS_ABORT_MSG_IF(!positionsFile.empty() && (radiusM <= 0.0 || outlierM > 0.0 || placementOnly),
                    "positionsFile replaces a disc placement: needs radiusM > 0, no outlierM, "
                    "no placementOnly");
    for (size_t at = 0; !sizePattern.empty() && at != std::string::npos;)
    {
        const size_t comma = sizePattern.find(',', at);
        g_sizePattern.push_back(static_cast<uint32_t>(
            std::stoul(sizePattern.substr(at, comma == std::string::npos ? comma : comma - at))));
        at = comma == std::string::npos ? comma : comma + 1;
    }
    g_burst = burst;
    NS_ABORT_MSG_IF(txJitterMs < 0.0 || txJitterMs * 1e-3 > 1.0 / framesPerSec,
                    "txJitterMs must lie in [0, one period]");
    NS_ABORT_MSG_IF(txSkewPpm < 0.0 || (txSkewPpm > 0.0 && txJitterMs <= 0.0),
                    "txSkewPpm must be >= 0 and needs the jittered source (txJitterMs > 0)");

    RngSeedManager::SetSeed(1);
    RngSeedManager::SetRun(seed);

    NodeContainer nodes;
    nodes.Create(nNodes);
    if (traceLinks > 0)
    {
        // A stream of its own (12288), set AT CONSTRUCTION: constructed with the default and
        // then SetStream, the variable first takes the next automatic stream index, and every
        // stream assigned after it (backoff, fading) shifts — a traced run was then not the
        // untraced run of the same seed. Held by results/raw/links_identity.csv.
        Ptr<UniformRandomVariable> pick =
            CreateObjectWithAttributes<UniformRandomVariable>("Stream", IntegerValue(12288));
        while (g_tracePairs.size() < traceLinks)
        {
            const uint32_t a = pick->GetInteger(0, nNodes - 1);
            const uint32_t b = pick->GetInteger(0, nNodes - 1);
            if (a != b) g_tracePairs.push_back({a, b});
        }
        g_traceGot.assign(traceLinks, {});
        g_traceSent.assign(traceLinks, {});
    }
    g_txBySrc.assign(nNodes, 0);
    g_rxBySrc.assign(nNodes, 0);
    if (perPair) g_pairRx.assign(nNodes, std::vector<uint64_t>(nNodes, 0));

    // Same equal-power single collision domain as the Bianchi scenario, for the same reason:
    // every node must contend with every other, with no capture and no spatial reuse.
    YansWifiChannelHelper channel;
    channel.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");
    channel.AddPropagationLoss("ns3::LogDistancePropagationLossModel",
                               "Exponent", DoubleValue(pathLossExp));
    if (rxPowerDbm < 0.0)       // replaces whatever the chain before it computed
        channel.AddPropagationLoss("ns3::FixedRssLossModel", "Rss", DoubleValue(rxPowerDbm));
    if (nakagamiM > 0.0)        // last in the chain, so the mean stays what came before it
        channel.AddPropagationLoss("ns3::NakagamiPropagationLossModel", "m0",
                                   DoubleValue(nakagamiM), "m1", DoubleValue(nakagamiM), "m2",
                                   DoubleValue(nakagamiM));
    YansWifiPhyHelper phy;
    phy.SetChannel(channel.Create());
    if (captureMarginDb >= 0.0)    // ns-3's capture of a stronger later frame (work package D)
        phy.SetFrameCaptureModel("ns3::SimpleFrameCaptureModel", "Margin",
                                 DoubleValue(captureMarginDb));
    if (txPowerDbm != 0.0)
    {
        phy.Set("TxPowerStart", DoubleValue(txPowerDbm));
        phy.Set("TxPowerEnd", DoubleValue(txPowerDbm));
    }

    WifiHelper wifi;
    NS_ABORT_MSG_IF(standard != "80211a" && standard != "80211p" && standard != "80211b",
                    "standard: 80211a | 80211p | 80211b");
    wifi.SetStandard(standard == "80211p"   ? WIFI_STANDARD_80211p
                     : standard == "80211b" ? WIFI_STANDARD_80211b
                                            : WIFI_STANDARD_80211a);
    if (standard == "80211a" && dataMode == "OfdmRate6Mbps")
    {
        // the published configuration, exactly: broadcast goes at the first basic rate, 6 Mb/s
        wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager",
                                     "DataMode", StringValue(dataMode),
                                     "ControlMode", StringValue(dataMode));
    }
    else
    {
        // Broadcast frames take NonUnicastMode, which otherwise falls back to the first basic
        // rate (WifiRemoteStationManager::GetNonUnicastMode): setting DataMode alone would send
        // every broadcast at 6 Mb/s (802.11a) or 3 Mb/s (802.11p) whatever the rate asked for.
        wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager",
                                     "DataMode", StringValue(dataMode),
                                     "ControlMode", StringValue(dataMode),
                                     "NonUnicastMode", StringValue(dataMode));
    }
    WifiMacHelper mac;
    mac.SetType("ns3::AdhocWifiMac");
    NetDeviceContainer devices = wifi.Install(phy, mac, nodes);
    Config::Set("/NodeList/*/DeviceList/*/$ns3::WifiNetDevice/RemoteStationManager/RtsCtsThreshold",
                UintegerValue(4692480)); // RTS/CTS off
    if (cwMin > 0)
    {
        // Broadcast frames are never retransmitted, so the window stays at its minimum.
        for (uint32_t i = 0; i < nNodes; ++i)
        {
            Ptr<WifiNetDevice> dev = DynamicCast<WifiNetDevice>(devices.Get(i));
            Ptr<Txop> txop = dev->GetMac()->GetTxop();
            NS_ABORT_MSG_IF(!txop, "the scenario's MAC has no DCF Txop");
            txop->SetMinCw(cwMin);
            txop->SetMaxCw(std::max(cwMin, txop->GetMaxCw()));
        }
    }

    if (!cwMinList.empty())
    {
        // Broadcast frames are never retransmitted, so each node's window stays at its minimum.
        std::vector<uint32_t> cws;
        for (size_t at = 0; at != std::string::npos;)
        {
            const size_t comma = cwMinList.find(',', at);
            cws.push_back(static_cast<uint32_t>(std::stoul(
                cwMinList.substr(at, comma == std::string::npos ? comma : comma - at))));
            at = comma == std::string::npos ? comma : comma + 1;
        }
        for (uint32_t i = 0; i < nNodes; ++i)
        {
            Ptr<Txop> txop = DynamicCast<WifiNetDevice>(devices.Get(i))->GetMac()->GetTxop();
            NS_ABORT_MSG_IF(!txop, "the scenario's MAC has no DCF Txop");
            txop->SetMinCw(cws[i % cws.size()]);
            txop->SetMaxCw(std::max(cws[i % cws.size()], txop->GetMaxCw()));
        }
    }
    if (slotUs > 0.0)
    {
        // The standard sets the slot at install (WifiPhy "Slot": set it after the PHY is
        // initialised); the channel-access manager reads it live, DIFS = SIFS + 2 slot.
        for (uint32_t i = 0; i < nNodes; ++i)
            DynamicCast<WifiNetDevice>(devices.Get(i))->GetPhy()->SetSlot(MicroSeconds(slotUs));
    }

    MobilityHelper mobility;
    Ptr<ListPositionAllocator> posAlloc = CreateObject<ListPositionAllocator>();
    if (radiusM > 0.0)
    {
        // Uniform in area. The variable takes a stream of its own, far from the automatic
        // ones, and is created only here: with radiusM = 0 no stream moves.
        Ptr<UniformRandomVariable> place = CreateObject<UniformRandomVariable>();
        place->SetStream(4096);
        for (uint32_t i = 0; i < nNodes; ++i)
        {
            const double r = radiusM * std::sqrt(place->GetValue(0.0, 1.0));
            const double a = place->GetValue(0.0, 2.0 * M_PI);
            posAlloc->Add(Vector(r * std::cos(a), r * std::sin(a), 0.0));
        }
    }
    else
    {
        for (uint32_t i = 0; i < nNodes; ++i) posAlloc->Add(Vector(i * 0.01, 0.0, 0.0));
    }
    mobility.SetPositionAllocator(posAlloc);
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mobility.Install(nodes);
    // Every node is placed as usual first, so the outlier moves no random stream.
    if (outlierM > 0.0)
        nodes.Get(0)->GetObject<MobilityModel>()->SetPosition(Vector(outlierM, 0.0, 0.0));
    if (!positionsFile.empty())
    {
        // Every node is placed as usual first (above), so reading a placement moves no stream.
        std::ifstream posIn(positionsFile);
        NS_ABORT_MSG_IF(!posIn, "positionsFile: cannot open " << positionsFile);
        std::string line;
        std::getline(posIn, line);
        NS_ABORT_MSG_IF(line != "node,x_m,y_m", "positionsFile: header must be node,x_m,y_m");
        std::vector<bool> seen(nNodes, false);
        while (std::getline(posIn, line))
        {
            if (line.empty()) continue;
            std::istringstream row(line);
            std::string f;
            std::vector<std::string> cols;
            while (std::getline(row, f, ',')) cols.push_back(f);
            NS_ABORT_MSG_IF(cols.size() != 3, "positionsFile: bad row " << line);
            const uint32_t i = std::stoul(cols[0]);
            NS_ABORT_MSG_IF(i >= nNodes || seen[i], "positionsFile: node " << i << " out of range or twice");
            seen[i] = true;
            nodes.Get(i)->GetObject<MobilityModel>()->SetPosition(
                Vector(std::stod(cols[1]), std::stod(cols[2]), 0.0));
        }
        NS_ABORT_MSG_IF(std::find(seen.begin(), seen.end(), false) != seen.end(),
                        "positionsFile: every node 0 .. nNodes - 1 needs a row");
    }
    if (placementOnly || perPair)
    {
        std::ofstream posOut(outPrefix + "_positions.csv");
        posOut << "node,x_m,y_m\n" << std::setprecision(17);
        for (uint32_t i = 0; i < nNodes; ++i)
        {
            const Vector v = nodes.Get(i)->GetObject<MobilityModel>()->GetPosition();
            posOut << i << "," << v.x << "," << v.y << "\n";
        }
    }
    if (placementOnly)
    {
        Simulator::Destroy();
        return 0;
    }

    PacketSocketHelper packetSocket;
    packetSocket.Install(nodes);
    const uint16_t protocol = 1;

    ApplicationContainer sinkApps, srcApps;
    for (uint32_t j = 0; j < nNodes; ++j)
    {
        PacketSocketAddress local;
        local.SetSingleDevice(devices.Get(j)->GetIfIndex());
        local.SetPhysicalAddress(devices.Get(j)->GetAddress());
        local.SetProtocol(protocol);
        PacketSinkHelper sink("ns3::PacketSocketFactory", Address(local));
        sinkApps.Add(sink.Install(nodes.Get(j)));
    }

    // Offered load per node = framesPerSec x frameSize. OnOff with a constant On period emits at
    // exactly DataRate, so the source is periodic rather than Poisson: that is the telemetry
    // pattern (a sensor sampling at Lambda), not an arbitrary arrival process.
    const uint64_t bps = static_cast<uint64_t>(framesPerSec * frameSize * 8.0);
    Ptr<UniformRandomVariable> skew;
    if (txSkewPpm > 0.0) skew = CreateObject<UniformRandomVariable>();
    for (uint32_t i = 0; i < nNodes; ++i)
    {
        PacketSocketAddress dest;
        dest.SetSingleDevice(devices.Get(i)->GetIfIndex());
        dest.SetPhysicalAddress(devices.Get(i)->GetBroadcast());
        dest.SetProtocol(protocol);
        if (txJitterMs > 0.0)
        {
            const double stretch =
                skew ? 1.0 + skew->GetValue(-txSkewPpm, txSkewPpm) * 1e-6 : 1.0;
            const bool heavy = i < nHeavy;
            Ptr<JitteredPeriodicSource> src = CreateObject<JitteredPeriodicSource>(
                Address(dest), Seconds(stretch / (heavy ? heavyFramesPerSec : framesPerSec)),
                Seconds((heavy ? heavyJitterMs : txJitterMs) * 1e-3),
                heavy ? heavyFrameSize : frameSize, i);
            nodes.Get(i)->AddApplication(src);
            srcApps.Add(src);
            continue;
        }
        OnOffHelper onoff("ns3::PacketSocketFactory", Address(dest));
        onoff.SetAttribute("OnTime", StringValue("ns3::ConstantRandomVariable[Constant=1]"));
        onoff.SetAttribute("OffTime", StringValue("ns3::ConstantRandomVariable[Constant=0]"));
        onoff.SetAttribute("DataRate", DataRateValue(DataRate(bps)));
        onoff.SetAttribute("PacketSize", UintegerValue(frameSize));
        srcApps.Add(onoff.Install(nodes.Get(i)));
    }

    // De-synchronise the sources: identical start times would make every node's periodic
    // transmission collide deterministically, which is an artifact, not DCF behaviour.
    Ptr<UniformRandomVariable> jitter = CreateObject<UniformRandomVariable>();
    jitter->SetAttribute("Min", DoubleValue(0.0));
    jitter->SetAttribute("Max", DoubleValue(1.0 / framesPerSec));
    for (uint32_t i = 0; i < srcApps.GetN(); ++i)
    {
        // a heavy node's start is drawn over its own period (same stream, one draw per node)
        srcApps.Get(i)->SetStartTime(Seconds(
            1.0 + (i < nHeavy ? jitter->GetValue(0.0, 1.0 / heavyFramesPerSec) : jitter->GetValue())));
        srcApps.Get(i)->SetStopTime(Seconds(1.0 + simTime));
    }
    // Sinks stop WITH the sources (audit F8): a longer-lived sink credits post-source drain.
    sinkApps.Start(Seconds(0.0));
    sinkApps.Stop(Seconds(1.0 + simTime));

    if (txJitterMs <= 0.0)      // the jittered source records its own sends
    {
        for (uint32_t i = 0; i < srcApps.GetN(); ++i)
        {
            // A trace sink observes; it cannot change the simulation. The bound variant is still
            // used only on request, so the default run executes exactly the published code.
            if (perNode)
                srcApps.Get(i)->TraceConnectWithoutContext("Tx",
                                                           MakeBoundCallback(&AppTxTraceFrom, i));
            else
                srcApps.Get(i)->TraceConnectWithoutContext("Tx", MakeCallback(&AppTxTrace));
        }
    }
    for (uint32_t i = 0; i < sinkApps.GetN(); ++i)
    {
        sinkApps.Get(i)->TraceConnectWithoutContext("Rx", MakeCallback(&SinkRxTrace));
        if (perPair)
            sinkApps.Get(i)->TraceConnectWithoutContext("Rx", MakeBoundCallback(&PairRx, i));
        if (traceLinks > 0)
            sinkApps.Get(i)->TraceConnectWithoutContext("Rx",
                                                        MakeBoundCallback(&SinkRxTraceAt, i));
    }

    if (traceMac)
    {
        g_macOut.open(outPrefix + "_mac.csv");
        g_macOut << "kind,node,uid,t_ns,value\n";
    }
    if (traceRx >= 1)
    {
        g_rxOut.open(outPrefix + "_rx.csv");
        g_rxOut << "kind,node,uid,t_ns,value\n";
    }
    if (traceStateNode >= 0)
    {
        g_stateOut.open(outPrefix + "_state.csv");
        g_stateOut << "start_ns,duration_ns,state\n";
    }
    if (traceAllRx)
    {
        g_allRxOut.open(outPrefix + "_allrx.csv");
        g_allRxOut << "rx,src,seq,t_ns\n";
        g_seqOn = true;
        g_nextSeq.assign(nNodes, 0);
    }
    for (uint32_t i = 0; i < nNodes; ++i)
    {
        Ptr<WifiNetDevice> dev = DynamicCast<WifiNetDevice>(devices.Get(i));
        Ptr<WifiPhy> ph = dev->GetPhy();
        if (traceMac)
        {
            dev->GetMac()->TraceConnectWithoutContext("MacTx",
                                                      MakeBoundCallback(&AuditMacEnqueue, i));
            ph->TraceConnectWithoutContext("PhyTxBegin", MakeBoundCallback(&AuditPhyTxBegin, i));
            ph->TraceConnectWithoutContext("PhyTxEnd", MakeBoundCallback(&AuditPhyTxEnd, i));
            dev->GetMac()->GetTxop()->TraceConnectWithoutContext(
                "BackoffTrace", MakeBoundCallback(&AuditBackoff, i));
        }
        if (traceRx >= 1)
        {
            ph->GetState()->TraceConnectWithoutContext("RxError",
                                                       MakeBoundCallback(&AuditRxError, i));
            ph->TraceConnectWithoutContext("PhyRxDrop", MakeBoundCallback(&AuditRxDrop, i));
        }
        if (traceRx >= 2)
        {
            ph->GetState()->TraceConnectWithoutContext("RxOk", MakeBoundCallback(&AuditRxOk, i));
            ph->TraceConnectWithoutContext("MonitorSnifferRx", MakeBoundCallback(&AuditSniff, i));
        }
        if (static_cast<int32_t>(i) == traceStateNode)
            ph->GetState()->TraceConnectWithoutContext("State", MakeCallback(&AuditPhyState));
        if (traceAllRx)
            sinkApps.Get(i)->TraceConnectWithoutContext("Rx", MakeBoundCallback(&AuditAllRx, i));
    }
    if (constants)
    {
        Ptr<WifiNetDevice> d0 = DynamicCast<WifiNetDevice>(devices.Get(0));
        Ptr<WifiPhy> ph = d0->GetPhy();
        Ptr<WifiMac> m = d0->GetMac();
        Ptr<Txop> tx = m->GetTxop();
        PointerValue pd, fc, ih;
        ph->GetAttribute("PreambleDetectionModel", pd);
        ph->GetAttribute("FrameCaptureModel", fc);
        ph->GetAttribute("InterferenceHelper", ih);
        auto name = [](Ptr<Object> o) {
            return o ? o->GetInstanceTypeId().GetName() : std::string("none");
        };
        Ptr<InterferenceHelper> ifh = ih.Get<InterferenceHelper>();
        WifiTxVector dataTv;
        dataTv.SetMode(WifiMode(dataMode));
        dataTv.SetPreambleType(WIFI_PREAMBLE_LONG);      // non-HT OFDM and long-preamble DSSS
        const Time ackAtDataMode = GetEstimatedAckTxTime(dataTv);
        std::ofstream c(outPrefix + "_constants.csv");
        c << "key,value\n"
          << "standard," << standard << "\n"
          << "data_mode," << dataMode << "\n"
          << "qos_supported," << m->GetQosSupported() << "\n"
          << "cw_min," << tx->GetMinCw() << "\n"
          << "cw_max," << tx->GetMaxCw() << "\n"
          << "aifsn," << static_cast<uint32_t>(tx->GetAifsn()) << "\n"
          << "slot_ns," << ph->GetSlot().GetNanoSeconds() << "\n"
          << "sifs_ns," << ph->GetSifs().GetNanoSeconds() << "\n"
          << "difs_ns," << (ph->GetSifs() + tx->GetAifsn() * ph->GetSlot()).GetNanoSeconds()
          << "\n"
          << "eifs_no_difs_ns_at_data_mode," << (ph->GetSifs() + ackAtDataMode).GetNanoSeconds()
          << "\n"
          << "preamble_detection_duration_ns,"
          << WifiPhy::GetPreambleDetectionDuration().GetNanoSeconds() << "\n"
          << "preamble_detection_model," << name(pd.Get<Object>()) << "\n"
          << "frame_capture_model," << name(fc.Get<Object>()) << "\n"
          << "error_rate_model," << name(ifh ? ifh->GetErrorRateModel() : nullptr) << "\n"
          << "cca_ed_threshold_dbm," << ph->GetCcaEdThreshold() << "\n"
          << "cca_sensitivity_dbm," << ph->GetCcaSensitivityThreshold() << "\n"
          << "rx_sensitivity_dbm," << ph->GetRxSensitivity() << "\n"
          << "tx_power_start_dbm," << ph->GetTxPowerStart() << "\n"
          << "tx_power_end_dbm," << ph->GetTxPowerEnd() << "\n"
          << "channel_number," << static_cast<uint32_t>(ph->GetChannelNumber()) << "\n"
          << "channel_width_mhz," << ph->GetChannelWidth() << "\n"
          << "queue_max_size," << tx->GetWifiMacQueue()->GetMaxSize() << "\n"
          << "queue_max_delay_ms," << tx->GetWifiMacQueue()->GetMaxDelay().GetMilliSeconds()
          << "\n";
    }
    Simulator::Stop(Seconds(2.0 + simTime));
    Simulator::Run();

    const double mean = g_delays.empty() ? 0.0
        : std::accumulate(g_delays.begin(), g_delays.end(), 0.0) / g_delays.size();
    // Each broadcast frame should be heard by (nNodes-1) peers; delivered fraction accounts for
    // collisions, which broadcast cannot retransmit away.
    const double expectedRx = static_cast<double>(g_txCount) * (nNodes - 1);
    std::ofstream out(outPrefix + ".csv");
    out << "key,value\n"
        << "nNodes," << nNodes << "\n"
        << "frameSize," << frameSize << "\n"
        << "framesPerSec," << framesPerSec << "\n"
        << "simTime," << simTime << "\n"
        << "seed," << seed << "\n"
        << "tx_frames," << g_txCount << "\n"
        << "rx_frames," << g_rxCount << "\n"
        << "delivered_frac," << (expectedRx > 0 ? g_rxCount / expectedRx : 0.0) << "\n"
        << "delay_mean_ms," << mean * 1e3 << "\n"
        << "delay_p50_ms," << Percentile(g_delays, 0.50) * 1e3 << "\n"
        << "delay_p95_ms," << Percentile(g_delays, 0.95) * 1e3 << "\n"
        << "delay_p99_ms," << Percentile(g_delays, 0.99) * 1e3 << "\n"
        << "delay_max_ms," << (g_delays.empty() ? 0.0 : *std::max_element(g_delays.begin(), g_delays.end())) * 1e3 << "\n";
    if (txJitterMs > 0.0) out << "tx_jitter_ms," << txJitterMs << "\n";
    if (txSkewPpm > 0.0) out << "tx_skew_ppm," << txSkewPpm << "\n";
    if (nHeavy > 0)
        out << "n_heavy," << nHeavy << "\n"
            << "heavy_frame_size," << heavyFrameSize << "\n"
            << "heavy_frames_per_sec," << heavyFramesPerSec << "\n"
            << "heavy_jitter_ms," << heavyJitterMs << "\n";
    out.close();
    if (traceLinks > 0)
    {
        std::ofstream traceOut(outPrefix + "_trace.csv");
        traceOut << "link,src,rx,got,sent_ms\n";
        for (uint32_t k = 0; k < g_tracePairs.size(); ++k)
        {
            std::string bits;
            for (uint8_t b : g_traceGot[k]) bits.push_back(b ? '1' : '0');
            traceOut << k << "," << g_tracePairs[k].first << "," << g_tracePairs[k].second << ","
                     << bits << ",";
            for (size_t j = 0; j < g_traceSent[k].size(); ++j)
                traceOut << (j ? " " : "") << std::fixed << std::setprecision(3)
                         << g_traceSent[k][j] * 1e3;
            traceOut << "\n";
        }
    }
    if (perNode)
    {
        std::ofstream nodesOut(outPrefix + "_nodes.csv");
        nodesOut << "node,tx_frames,rx_copies,delivered_frac\n";
        for (uint32_t i = 0; i < nNodes; ++i)
        {
            const double want = static_cast<double>(g_txBySrc[i]) * (nNodes - 1);
            nodesOut << i << "," << g_txBySrc[i] << "," << g_rxBySrc[i] << ","
                     << (want > 0 ? g_rxBySrc[i] / want : 0.0) << "\n";
        }
    }
    if (perPair)
    {
        std::ofstream pairsOut(outPrefix + "_pairs.csv");
        pairsOut << "src,rx,tx_frames,rx_frames\n";
        for (uint32_t a = 0; a < nNodes; ++a)
            for (uint32_t b = 0; b < nNodes; ++b)
                if (a != b) pairsOut << a << "," << b << "," << g_txBySrc[a] << ","
                                     << g_pairRx[a][b] << "\n";
    }
    if (g_macOut.is_open()) g_macOut.close();
    if (g_rxOut.is_open()) g_rxOut.close();
    if (g_stateOut.is_open()) g_stateOut.close();
    if (g_allRxOut.is_open()) g_allRxOut.close();
    Simulator::Destroy();
    return 0;
}
