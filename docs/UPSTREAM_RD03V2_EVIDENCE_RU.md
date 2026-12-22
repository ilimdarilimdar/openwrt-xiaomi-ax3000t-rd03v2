# RD03v2 upstream evidence review — 2026-12-22

> Scope: Xiaomi AX3000T **RD03v2 / Qualcomm IPQ5018 + QCN6122 only**. This report reviews public evidence for ADCDS OpenWrt v2.1.4 and records what it does and does not prove for this fork's experimental Dual-WAN branch. It is not a firmware release note and does not authorize flashing.

## Executive result

- Latest upstream release found for the RD03v2 port: **ADCDS v2.1.4**, published 2026-11-17. No later confirmed release was found in the repository's Releases/tags/commit history during this review.
- Upstream demonstrated that mwan3 and luci-app-mwan3 install and that IPv4 load balancing/failover work with **two simulated uplinks** on an RD03v2. This is useful integration evidence, but it is not a real two-ISP cable-pull test or a proof of WAN aggregation.
- Upstream v2.1.4 does **not** contain the v1.14 ECM FIB-rule notifier fix. The upstream v2 validation document explicitly says issue #36 was not reproduced on its v2 bench and that a full mwan3 + PPPoE rig is needed. This fork's patch 9002 is a separate v2/QSDK 14.0 adaptation; it must not be described as upstream functionality or runtime-validated.
- Upstream maintainer guidance is to keep firewall flow offloading disabled when NSS is active. A user report on 2026-12-21 says disabling flow offloading stopped WAN-triggered reboot loops, but the causal mechanism is not proven. Preserve the upstream default and test the exact UCI options independently; do not add a blanket enablement.
- Four open v2.1.4 field reports (#62–#65) merit explicit regression coverage: WAN-associated reboots, client-dependent 2.4 GHz HE20 rate collapse, dnsmasq UDP receive drops, and one recoverable Q6 firmware assertion.
- **Decision for this fork: WAIT / CHECK.** Do not flash this branch. Its current 9002 candidate still needs fresh exact-source CI/build, verifier, fault injection, lockdep/KASAN and second-device hardware testing.

## Evidence and confidence

| Topic | Primary evidence | What it establishes | What it does not establish |
|---|---|---|---|
| Upstream release | [ADCDS v2.1.4 release](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/releases/tag/v2.1.4) | A published RD03v2 build, kernel 6.18.55 / OpenWrt SNAPSHOT revision r0+38072-a673900609 | Readiness of this fork's custom image |
| Wired NSS/ECM | [Upstream VALIDATION.md](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/blob/v2.1.4/VALIDATION.md) | Upstream reports 931/932 Mbit/s routed wired throughput with ECM acceleration and CPU about 95% idle on its test rig | Two-WAN aggregate throughput, all traffic types, another router's line rate or this fork's patch |
| mwan3 package and IPv4 baseline | [Issue #60](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/60) | Missing nft-backed iptables dependencies were added to the v2.1.4 feed; maintainer reports package install, IPv4 load balancing and failover with two simulated uplinks; another user confirmed install and configuration | Real ISP links, physical cable-pull failover, long-duration soak, IPv6 or NSS counter correctness |
| FIB policy-rule handling | [Issue #36](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/36), [v1.14 release](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/releases/tag/v1.14), [v2 validation](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/blob/v2.1.4/VALIDATION.md) | v1.x patch 0030 addressed a reproduced ECM/policy-rule stall; v2.1.4 validation says its v2 bench did not reproduce #36 and the full mwan3 + PPPoE rig remains needed | That v1 patch can be copied unchanged to v2, or that v2.1.4 has the notifier |
| AmneziaWG | [ADCDS AmneziaWG documentation](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/blob/v2.1.4/docs/amneziawg.md) | Tunnel works; upstream reports about 49/31 Mbit/s and CPU saturation in its v2.0.0 test; ordinary WAN NAT remained NSS-offloaded | NSS acceleration of the AWG tunnel or the same throughput on v2.1.4 / this fork |

## v2.1.4 field reports

### #62 — reboot when WAN is connected

[Issue #62](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/62)

Reports include repeated reboot loops when a WAN link is connected. One reporter observed the behavior on a 100-Mbit/s WAN link but not behind a gigabit upstream; another user on 2026-12-21 reported that disabling flow offloading stopped the reboots.

The maintainer's response says NSS already offloads eligible connections and firewall flow offloading should remain off on this build. The maintainer did not prove that the setting caused the reboot loop. One test on the maintainer's bench survived a load campaign, so the reports do not establish a universal failure.

**Fork action:** keep flow-offloading defaults unchanged/off unless the exact setting is verified. Record `flow_offloading` and `flow_offloading_hw` separately; do not infer which one a third-party UI toggle changed. On an isolated second RD03v2, compare the documented default with one variable changed at a time, capturing netconsole before any WAN-triggered reboot. Do not perform this experiment on the primary router.

### #63 — 2.4 GHz HE20 TX rate collapse

[Issue #63](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/63)

A reporter measured intermittent AP-to-client TX-rate drops to 6 Mbit/s with the IPQ5018 2.4 GHz radio in HE20. On an Intel AX201 client, the reported download was 4–21 Mbit/s in HE20 versus 48–64 Mbit/s in HT20. On a Samsung S24 at stronger signal, HE20 remained faster on average in the follow-up, despite repeated rate collapses (19 of 63 station samples at 6 Mbit/s). The behavior is client-dependent; the report did not prove a universal HE20 regression.

**Fork action:** do not force HT20 globally as a blanket fix. Add comparative tests using at least one Intel AX201-class client and one modern phone; collect station TX/RX bitrate, retries/failures, channel busy time, throughput and latency under load. Keep the 5 GHz test separate.

### #64 — dnsmasq UDP receive path

[Issue #64](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/64)

A user reports dnsmasq UDP DNS/DHCP sockets stop receiving while the process remains alive. The issue's diagnosis associates rising `/proc/net/udp` socket drops and `Udp: RcvbufErrors` with the Linux 6.18 UDP receive queue. The reporter also lists non-stock socket-buffer settings, dnsmasq settings and package revisions; the report explicitly says the cause is not confirmed and earlier configuration changes may contribute. DNS/DHCP traffic addressed to the router is host-terminated, not an NSS-forwarded flow.

**Fork action:** retain as an open upstream field report, not a confirmed generic kernel defect. On the isolated test device, record `/proc/net/udp`, `/proc/net/snmp`, dnsmasq version/configuration and memory counters during controlled DNS/DHCP tests. Do not silently add an automatic dnsmasq restart watchdog to the firmware without a reproducible test and a defined failure detector.

### #65 — Q6 firmware assertion

[Issue #65](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/65)

One report records a Q6 assertion on a 5 GHz AP (QCN6122, HE80, channel 36) after about 9.5 days. The kernel restarted the Q6/user-PD and the radio recovered in roughly three seconds; the router itself did not reboot. The reporter had NSS Wi-Fi offload enabled and could not identify a trigger; no repeat was reported in the subsequent observation period.

**Fork action:** include a multi-day Wi-Fi/NSS soak and preserve Q6/remoteproc logs. Treat this as a single observed event, not a confirmed general failure rate.

## Interpretation for this fork's ECM/NSS Dual-WAN work

1. Upstream v2.1.4 has package-level and simulated IPv4 mwan3 evidence (#60). That does not validate this fork's FIB notifier candidate or the interaction of its 9002 patch with the complete pinned ECM feed series.
2. Upstream v1.14's patch 0030 and this fork's v2 patch 9002 are distinct implementations against different kernel/QSDK source combinations. Never copy or claim equivalence without exact-source apply, compilation and runtime validation.
3. The notifier invalidates ECM accelerated connections after FIB rule ADD/DEL. It does not migrate conntrack marks, keep a TCP session alive across different public WAN addresses or necessarily observe mwan3's tracker-only `disconnected` event when no FIB rule is removed.
4. mwan3 distributes independent connections. It does not bond two WANs into one higher-bandwidth TCP session. A measured sum above one ISP's line rate requires multiple independent flows, with per-WAN byte counters proving distribution.
5. The NSS hardware path and firewall flow offloading are not interchangeable. Do not enable a generic flow-offloading switch on top of NSS based on the label shown by a third-party manager.

## Required acceptance sequence for the fork

- [ ] Fresh exact-source preflight against the pinned QSDK archive and all sorted ECM patches.
- [ ] Full CI build of the exact current source/test HEAD; verify the final image and module fingerprints. PREPARE_ONLY or standalone preflight is not a full build.
- [ ] Compile the exact 9002 patch; test registration failure, initial FIB replay, ADD/DEL churn, teardown, worker drain and error unwind.
- [ ] Run lockdep/KASAN or an equivalent focused kernel test for RTNL/frontend-lock ordering.
- [ ] Install only on the second RD03v2 with a verified image, checksum, backup and tested recovery route.
- [ ] Test WAN1 only and WAN2 only; capture NSS/ECM active-flow counters, CPU, throughput, RTT, jitter and packet loss.
- [ ] Test IPv4 failover separately for tracker `disconnected`, netifd `ifdown`, physical cable pull and WAN restoration. Capture conntrack marks, per-WAN packets, `ip rule`, all route tables and ECM counters.
- [ ] Test weighted balancing with multiple independent TCP/UDP flows. Do not use a single TCP speed test as a WAN-bonding test.
- [ ] Verify flow-offloading defaults and NSS behavior without enabling software flow offloading; run controlled comparisons only on the secondary router.
- [ ] Test AmneziaWG as a separate CPU-path workload, then verify ordinary non-VPN NAT still uses NSS.
- [ ] Run Wi-Fi client-specific HE20/HT20 tests, DNS/DHCP regression tests and a multi-day Q6/NSS soak.

## Stock MiWiFi and update boundary

The user's known starting stock image is MiWiFi 2.0.28. This review did not independently verify a signed Xiaomi OTA/CDN image and OTA rollout timeline for 2.0.31. Do not treat third-party firmware index metadata or user reports as equivalent to an official Xiaomi recovery image. For this fork, keep the documented 2.0.28 route as the known baseline until the exact RD03v2 image, signature/hash, OTA metadata and recovery procedure are independently checked.

Upstream ADCDS documents in-place `sysupgrade` for updates within its v2 release line and notes that added packages must be reinstalled. That statement applies to the upstream image's tested release path. It does **not** make this experimental fork branch installable: this branch's 9002 candidate has not passed the current full CI/build/runtime acceptance gates, and CI artifacts use a disposable signing key plus `example.invalid`.

## Source register

- [ADCDS v2.1.4 release](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/releases/tag/v2.1.4)
- [ADCDS v2.1.4 VALIDATION.md](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/blob/v2.1.4/VALIDATION.md)
- [Issue #36 — ECM and mwan3 policy routing](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/36)
- [Issue #60 — mwan3 nft dependencies and simulated IPv4 uplinks](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/60)
- [Issue #62 — WAN-triggered reboot reports](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/62)
- [Issue #63 — 2.4 GHz HE20 TX rate](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/63)
- [Issue #64 — dnsmasq UDP receive report](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/64)
- [Issue #65 — Q6 firmware assertion](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/65)
- [ADCDS AmneziaWG documentation](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/blob/v2.1.4/docs/amneziawg.md)

---
**Review date:** 2026-12-22  
**Status:** documentation/evidence update only; no firmware source, feed pin, Kconfig, ECM patch or test executable changed.
