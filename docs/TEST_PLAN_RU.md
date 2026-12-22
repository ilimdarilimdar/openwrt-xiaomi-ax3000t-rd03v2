# План испытаний и приёмки Xiaomi AX3000T RD03v2 Custom Firmware

**Назначение:** воспроизводимая последовательность проверок собственной ветки OpenWrt/NSS с mwan3 до установки, во время стендовой эксплуатации и перед выпуском.

Актуальные незакрытые задачи и зависимости этапов ведутся в [реестре OPEN_ITEMS_REGISTER_RU.md](OPEN_ITEMS_REGISTER_RU.md).

**Целевая платформа:** Xiaomi Mi Router AX3000T, аппаратная ревизия RD03v2, Qualcomm IPQ5018, 256 MiB RAM, NAND.

**Базовое правило:** каждый этап имеет отдельный результат. Успешная проверка исходников не означает успешную сборку; успешная сборка не означает корректную работу на плате; работа на плате не означает готовность релиза.

---

## 1. Статусы проверки

Использовать только следующие статусы:

- **PASS** — проверка выполнена, критерии пройдены, доказательства сохранены.
- **FAIL** — проверка выполнена, критерий не пройден.
- **NOT TESTED** — проверка не запускалась.
- **INCONCLUSIVE** — данных недостаточно или результат неоднозначен.
- **NOT APPLICABLE** — проверка объективно не относится к конфигурации.

Не заменять NOT TESTED на PASS. Не называть образ «стабильным» по одному успешному запуску.

## Upstream regression baseline — 2026-12-22

Внешние сообщения ADCDS v2.1.4 по RD03v2 добавлены в
[отдельный реестр доказательств](UPSTREAM_RD03V2_EVIDENCE_RU.md).
Issue #60 подтверждает только package installation и IPv4 mwan3
load balancing/failover на двух simulated uplinks. Issue #62–#65 добавлены
как регрессионные входы. Это не меняет статусы CI, C build или hardware
validation этого форка и не закрывает ни одну задачу.

## 2. Текущий baseline и validation status — 2026-12-22

Code/test integration checkpoint: `2e33768bf68295c674fd8b657241d029ab338460`; resolve the current branch HEAD from the live GitHub ref before every run.
Current patch blob: `86454d5c8f8d786f2694f5ec2068141fa9e732a6` (9 sections / 22 hunks).
Current harness: commit `97b617567a33d2384cbadd2029298ce12bf34c2d`, blob
`0f93bcfb33ec656ff28bf6ea091ef98aa09bfa05` (1,162 lines). Current build
helper blob: `b05fa5d415ee3c04e53afb2ddd472a9415a3bcd5`.

| Этап | Результат на текущей ревизии |
|---|---|
| RD03v2 / IPQ5018 target, NSS base и pinned feed | Исходники и pins присутствуют; это не подтверждает работу custom Dual-WAN |
| mwan3 2.12.5 / LuCI / nft-backed xtables | Пакеты выбраны в конфигурации; upstream #60 проверял только два simulated uplinks; hardware/runtime нашего форка **NOT TESTED** |
| ECM patch 9002 | Текущая редакция обновлена после последнего исторического preflight; exact QSDK apply/full 32-patch queue для текущего blob **NOT TESTED** |
| Current harness | Последняя ревизия добавила проверку `-ENOENT` diagnostic; fresh `bash -n` и full script execution для текущего blob **NOT TESTED** |
| CI #124 | Более ранняя ECM revision compiled and images generated; final `verify-v2` **FAIL** |
| CI #127 | Static + PREPARE_ONLY **PASS** для старой ревизии; full-build прерван runner shutdown (exit 143) |
| CI #128–#129 | Cancelled before jobs; #129 remains latest visible run |
| Current checkpoint `2e33768bf68295c674fd8b657241d029ab338460` | Нет workflow run и commit status; latest full CI evidence не относится к текущему patch |
| C compilation / final verifier текущего ECM | **NOT TESTED** |
| Registration failure injection / replay / worker churn | **NOT TESTED** |
| Lockdep/KASAN / module load-unload | **NOT TESTED** |
| Реальный firewall4/mwan3, два WAN, failover и NSS mark datapath | **NOT TESTED** |
| Hardware throughput/RTT/loss, Wi-Fi soak, Warface | **NOT TESTED** |

**Исторический standalone PASS:** ранее точный QSDK archive hash/apply, sorted 32-patch queue,
source/lifecycle guards и `bash -n` проходили для старых blob:
patch `3dbe8c97bdab7ee7452fc49b4ae77580788ef659`, harness
`4ace8bf4feed3a2fed02103a9707660ab7054526`. Эти результаты не засчитываются
для текущих blob `86454d...` / `0f93bc...`.

Workflow is reported active and has boolean manual dispatch. The connected
GitHub interface does not provide a dispatch action; owner must trigger
`full_build=false` and then `true` in GitHub Actions UI. CI artifacts use
a disposable signing key and `example.invalid`; do not flash them.

### ECM lock-order source audit — 2026-11-16
### Historical harness duplication defect and correction — 2026-11-17

At the historical harness revision, commit `325ac7a` had a second source-preflight block exactly matching 759/759 lines of the first block. It repeated the source archive download, raw patch application, complete 32-patch queue and source assertions. This was removed (760 lines) in `d81ab86289ccb0f917aacdf553264554208cc7f3`. A separate repeated 27-line IPsec self-test was removed in `7a7df3c6228864ccc8f0a5245a637ebacee5b73e`. The then-current script had 1,175 lines. A whole-file grep falsely matched separate runtime route sysctl handlers; a later commit scoped the return-status check to `ecm_db_init()`. These historical PASS results do not validate the later current patch/harness blobs.

Historical caution: run #127 reports 19 patch hunks for an older 9002 revision and does not validate the current patch. The 22-hunk patch at that historical point passed exact QSDK 14.0 archive apply and the full 32-patch feed series in a standalone run. Later patch/harness changes require a fresh run. C compilation and CI remain required.


### Exact NSS feed IPsec/XFRM notifier exclusion — 2026-11-17

The project pins `ADCDS/nss-packages` at `57c0fa18f847f6cb23992ff3493c6a9131246f4c`. At this exact feed commit, `qca-nss-clients/Makefile` pins client source version `51be82d` and defines no IPSECMGR, XFRM or KLIPS KernelPackage. `qca-nss-clients/Config.in` does define `NSS_NLIPSEC_ENABLE`, but only as `default y if NSS_DRV_IPSEC_ENABLE`; `qca-nss-drv/Config.in` sets `NSS_DRV_IPSEC_ENABLE` default n. The driver Makefile also forces the option off when neither it nor `kmod-ipsec` is selected.

The harness now checks that feed pin and source version, fails if IPSECMGR/XFRM/KLIPS package definitions appear, and rejects `NSS_DRV_IPSEC_ENABLE`, `NSS_NLIPSEC_ENABLE`, `kmod-ipsec`, `kmod-ipt-ipsec` and prospective IPSECMGR/XFRM/KLIPS package symbols in either y or m state. This closes a metadata/configuration gap in the earlier guard, but remains static: other feeds can add notifier subscribers, and runtime lockdep is still mandatory. Sources: [pinned clients Makefile](https://github.com/ADCDS/nss-packages/blob/57c0fa18f847f6cb23992ff3493c6a9131246f4c/qca-nss-clients/Makefile), [clients Kconfig](https://github.com/ADCDS/nss-packages/blob/57c0fa18f847f6cb23992ff3493c6a9131246f4c/qca-nss-clients/Config.in), [driver Kconfig](https://github.com/ADCDS/nss-packages/blob/57c0fa18f847f6cb23992ff3493c6a9131246f4c/qca-nss-drv/Config.in), [driver Makefile](https://github.com/ADCDS/nss-packages/blob/57c0fa18f847f6cb23992ff3493c6a9131246f4c/qca-nss-drv/Makefile).

Проверен закреплённый QSDK ECM source SHA `7894b769eeb64f1c44fde547a107a8b866997590`. GitLab tree содержит 81 C-файл, но это enumeration, не заявление о полном ручном просмотре всех файлов. Прямой разбор охватил восемь `frontends/cmn/` translation units с family-lock acquisitions и отдельные `ecm_interface.c`, `ecm_db_connection.c`, `ecm_db.c`, `ecm_db_listener.c`, `ecm_notifier.c`. В восьми рассмотренных family-lock translation units прямых RTNL acquisition или `ASSERT_RTNL*` не найдено; единственный прямой `rtnl_lock()` в отдельно просмотренном `ecm_interface.c` находится в WLAN hook-registration helper без family-lock acquisition.

Косвенный путь через DB listener изучен: `ecm_db_connection_add()` синхронно вызывает connection listener, пока вызывающий ECM packet path ещё держит family lock. Listener идёт в `ecm_notifier_connection_added()`, который возвращается до atomic notifier chain при `ecm_notifier_count == 0`. PREPARE_ONLY artifact #127 `14185375390` (ZIP SHA-256 `5f29e8a7554d2dc035410eedd1fd92c0da615bed348e78ead910ace23c11e0d7`) показывает, что `CONFIG_PACKAGE_kmod-ipsec`, `CONFIG_PACKAGE_kmod-ipt-ipsec` и `NSS_DRV_IPSEC_ENABLE` не выбраны; известный XFRM/IPsec notifier client не входит в текущий образ. При включении IPsec/XFRM или другого notifier subscriber call graph надо проверить повторно.

Harness guard проверяет весь translation unit с family lock и запрещает прямые RTNL acquisition/assertions. Он требует unconditional cancel/cleanup после failed initial replay, фиксирует exact NSS feed pin `57c0fa18f847f6cb23992ff3493c6a9131246f4c` и qca-nss-clients source `51be82d`, проверяет оба NSS package Makefiles на отсутствие IPSECMGR/XFRM/KLIPS KernelPackage declarations и отклоняет семь прямых/производных IPsec Kconfig/package selectors в y/m. Полный harness на актуальном code/test HEAD прошёл exact archive apply, full 32-patch queue и source/lifecycle guards. Compile и lockdep не запускались.

The gate-first implementation, unconditional failed-registration cleanup guard and exact NSS IPsec/XFRM/KLIPS metadata guard remain source candidates only. Full-script Bash syntax and exact QSDK archive/32-patch preflight PASS in a standalone run; GitHub Actions has no run/status for code/test HEAD `bcd83fd`. C compilation, full verify, fault injection and runtime remain NOT TESTED. CI artifacts use a temporary key and example.invalid; they are not releases and must not be flashed.

### Исторические результаты preflight #106–#108

Старые workflow #106–#108 ниже приведены для истории source-preflight и callback guards. Они не заменяют актуальный baseline в таблице выше и не означают, что исправления после CI #124 уже перепроверены.

### Подтверждение ECM source preflight

Workflow [#106](https://github.com/ilimdarilimdar/openwrt-xiaomi-ax3000t-rd03v2/actions/runs/43729319036)
на функциональной ревизии `006e14a5d0348528a021943b1fd595cc233451db`
прошёл Static и PREPARE_ONLY. Лог шага ECM preflight подтверждает:

- 9 уникальных file sections и 19 корректных unified-diff hunks;
- загрузку и SHA-256 проверку точного архива QSDK 14.0
  (`7894b769eeb64f1c44fde547a107a8b866997590`);
- успешный `git apply --check` к чистому pinned source;
- успешное применение patch 9002 после всех 31 закреплённых feed patches,
  включая RD03v2 patch 9001;
- совпадение lock/counter операций для IPv4/IPv6 и шести packet-hook чтений;
- атомарный snapshot pending bits под RTNL, закрытие frontend gates до
  `synchronize_net()` и DB defunct walk;
- порядок FIB notifier registration, init unwind, normal exit и drain worker
  перед frontend teardown.

Это подтверждает **применимость и статически проверенную последовательность
кода**, но не компиляцию C и не runtime-корректность на роутере.

### Полная сборка

Workflow [#107](https://github.com/ilimdarilimdar/openwrt-xiaomi-ax3000t-rd03v2/actions/runs/43729849069)
запущен commit `eba9d0231c6b85842f540bb0091c3d81ac76bb0a`: Static и PREPARE_ONLY
успешны, job `Full signed-image build and verify-v2` находится в работе.
Workflow [#108](https://github.com/ilimdarilimdar/openwrt-xiaomi-ax3000t-rd03v2/actions/runs/43729952928)
поставлен в очередь из-за второго test-only commit `a0e72ce`; он проверяет
более строгий callback guard при той же функциональной firmware revision.
Два запуска не являются двумя независимыми проверками архитектуры.

Оба full-build workflow используют временный P-256 signing key и URL пакетов
`example.invalid`, загружают только build logs и не публикуют пользовательский
release. Не устанавливать такой CI-образ на основной или тестовый роутер.

### Ограничения CI и конфигурации

PREPARE_ONLY успешно собирает pinned sources/feeds и генерирует итоговую
конфигурацию, однако Kconfig-циклы Qt5 GUI, fwknopd и squeezelite-custom
требуют отдельной классификации по логам. NSS dependency guard patch 0014
ограничивает зависимость LuCI NSS на целевой IPQ50xx конфигурации до
`nss-tools-dwmac`; workflow проверяет этот guard статически. Не удалять
предупреждения ради формально чистого отчёта.

## 3. Этап A — проверка исходников и конфигурации

Перед каждым прогоном записать:

- полный SHA рабочего коммита;
- upstream commit из `upstream.lock`;
- все feed commits из `feeds.lock`;
- версию/дату ECM и kernel line;
- список tree patches и feed overlay;
- параметры сборки: TAG, JOBS, TREE, RD03V2_WS;
- версию workflow и номер запуска.

Проверить:

1. Target ровно один: `xiaomi_mi-router-ax3000t-v2`.
2. Профиль памяти/радио соответствует именно 256 MiB RD03v2.
3. Все обязательные NSS/ath11k symbols сохранились после `make defconfig`.
4. `mwan3`, `luci-app-mwan3`, `iptables-nft`, `ip6tables-nft`, `xtables-nft`, `ipset` и расширения conntrack/ipopt выбраны.
5. Не произошло незаметной подмены nft backend на legacy xtables.
6. Пакеты AWG/WireGuard/SQM имеют ожидаемое состояние (встроены в образ или собираются в отдельный репозиторий) и не смешиваются с утверждением об NSS offload.
7. Нет приватного ключа, паролей, конфигураций VPN, реальных публичных IP или иных секретов в Git.
8. Локальный тест `tools/test-install-v2-signing-key.sh` проходит; статический guard подтверждает RD03v2-only зависимость `luci-app-nss`.

**Критерий PASS:** все ожидаемые символы присутствуют в итоговом `.config`, feeds стоят на закреплённых SHA, overlays/patches применены без обхода ошибок, а результаты сохранены.

## 4. Этап B — PREPARE_ONLY

Проверить артефакт подготовки, а не только зелёный статус GitHub Actions:

- `feeds-update.log`;
- `feeds-install.log`;
- `defconfig.log`;
- `config.final.txt`;
- `diffconfig.txt`;
- `tmp/.config-package.in` — полный сгенерированный граф Kconfig-зависимостей.

Обязательно разобрать:
- неразрешённые зависимости пакетов;
- сообщения об отсутствующих пакетах;
- Kconfig recursive dependency;
- предупреждения о переопределении choice symbols;
- feed clone/fetch warnings;
- несовпадения pinned commit.

Предупреждение можно классифицировать как безвредное только после проверки его источника и подтверждения итогового состояния. Не удалять диагностику из логов для получения «чистого» отчёта.

**Критерий PASS:** источники и feeds получены с ожидаемых ревизий, defconfig завершился с кодом 0, целевые symbols сохранены, все существенные предупреждения классифицированы.

## 5. Этап C — полная сборка

Для текущего CI-run фиксировать отдельно:

1. подготовку/генерацию временного signing key;
2. `make download`;
3. `make -jN BUILD_LOG=1`;
4. package indexing;
5. создание Wi-Fi initramfs installer pair;
6. `tools/verify-v2.sh --tree`;
7. создание и загрузку логов.

При ошибке определить точный первый провалившийся шаг. Не считать тайм-аут runner, нехватку диска или памяти ошибкой исходников, пока это не подтверждено логом.

**Критерий PASS:** сборка завершилась с кодом 0, все проверки `verify-v2.sh` имеют PASS, отсутствуют необъяснённые FAIL, а kernel/modules/image относятся к одному и тому же pinned build tree.

**Примечание:** успешный CI-build с временным ключом и `example.invalid` подтверждает компиляцию и проверки, но не пригодность образа к установке.

## 6. Этап D — выпускопригодность артефактов

До создания реального релиза отдельно выполнить и зафиксировать:

- соответствие имени/профиля образа точной ревизии RD03v2;
- проверку factory/initramfs и sysupgrade типов по назначению;
- проверку содержимого rootfs/пакетов в самом образе, а не только staging directory;
- SHA-256 каждого артефакта;
- корректность package manifest и vermagic у kernel modules;
- наличие правильного публичного ключа и доступность подписанного package repository;
- соответствие URL репозитория фактическому опубликованному репозиторию;
- отсутствие временного signing key и `example.invalid` в релизной конфигурации;
- release notes с явным списком NOT TESTED.

Никогда не переиспользовать временный CI-ключ как ключ стабильного обновления. Смена ключей подписи должна быть отдельной контролируемой процедурой.

## 7. Этап E — подготовка аппаратного стенда

Первое устройство для испытаний — только вторичный AX3000T RD03v2, не основной маршрутизатор дома.

Перед установкой:
- визуально подтвердить аппаратную ревизию RD03v2;
- сверить образ и SHA-256;
- сохранить текущую конфигурацию и доступные резервные копии;
- иметь проверенный путь восстановления к рабочей прошивке;
- обеспечить проводное подключение и локальный доступ;
- не полагаться на Wi-Fi для первичной установки/восстановления;
- зафиксировать исходное состояние и версии;
- иметь независимый доступ к питанию и не прерывать запись NAND.

Установка выполняется только по официальной процедуре проекта для точной ревизии. Не использовать общий sysupgrade/WebUI путь от другой аппаратной ревизии. Не запускать команды записи во flash до прохождения этапов A–D и проверки процедуры восстановления.

## 8. Этап F — первичная загрузка и базовая функциональность

После успешной установки на стендовое устройство:

- подтвердить, что система загрузилась и не уходит в reboot loop;
- проверить наличие всех LAN-портов и фактическую DSA-разметку;
- проверить оба диапазона Wi-Fi;
- проверить доступ к LuCI и SSH;
- проверить время, DNS, DHCP и firewall4;
- записать kernel log, system log, uptime, свободную RAM и состояние NAND;
- перезагрузить устройство штатным способом и повторить базовые проверки.

Не считать доступность LuCI доказательством исправности сетевого datapath.

**Критерий PASS:** штатная загрузка повторяется, LAN/Wi-Fi работают, отсутствуют kernel oops/panic и необъяснимые перезапуски, доступ к восстановлению сохраняется.

## 9. Этап G — WAN1 и WAN2 по отдельности

До включения mwan3 проверить каждый WAN независимо.

Для каждого канала записать:
- физический порт и DSA netdev;
- имя logical interface netifd;
- IPv4/IPv6 адреса и тип получения;
- gateway, DNS, MTU и инкапсуляцию;
- таблицу маршрутизации и default route;
- ping/RTT/loss до нескольких контрольных адресов;
- стабильный TCP download/upload;
- CPU, RAM и NSS/ECM counters, если соответствующие интерфейсы доступны.

Тестировать одинаковым клиентом, сервером и интервалом. Сначала снять baseline без балансировки. Отдельно записать поведение, если IPv6 у провайдера отсутствует.

**Критерий PASS:** WAN1 и WAN2 отдельно обеспечивают маршрутизацию и DNS, интерфейс не флапает, default route предсказуем, значения измерений сохранены.

## 10. Этап H — firewall4 и mwan3

Начать только с failover. Балансировку не добавлять до успешной проверки.

Проверить:
1. `iptables --version` и `ip6tables --version` показывают `nf_tables`.
2. firewall4 остаётся активен.
3. После запуска mwan3 создаются ожидаемые mangle chains и ipsets.
4. `mwan3 status` показывает правильные logical interfaces.
5. `ip -4 rule`, `ip -6 rule` и все routing tables содержат ожидаемую policy routing конфигурацию.
6. Повторные ifdown/ifup и restart mwan3 не ломают firewall4 ruleset.
7. Failover WAN1 → WAN2 и WAN2 → WAN1 реально проверяется отключением физического линка и отдельным тестом потери upstream reachability.

Для каждого перехода измерить:
- время обнаружения отказа;
- время восстановления новых соединений;
- какой WAN обслуживает новые потоки;
- судьбу уже открытых TCP/UDP сессий;
- наличие conntrack/NAT stale state;
- изменения routes/rules/fwmarks;
- kernel log и ECM/NSS counters.

Не обещать сохранение существующей NAT-сессии при смене WAN: смена публичного IP/пути обычно требует нового соединения.

**Критерий PASS:** новые соединения уходят через доступный uplink; после восстановления канала маршруты и policy rules возвращаются в ожидаемое состояние; firewall4 остаётся согласованным; нет зависших новых потоков или kernel errors.

## 11. Этап I — балансировка и суммарная пропускная способность

Проводить после failover.

- Запустить несколько независимых TCP-потоков одновременно.
- Для каждого потока записать исходный WAN и итоговый WAN по счетчикам.
- Сравнить суммарную скорость с отдельными baseline WAN1 и WAN2.
- Проверить, что один TCP flow не интерпретируется как bonding.
- Отдельно измерить CPU, RAM, NSS/ECM counters и latency.
- Повторить тест с длительной передачей и параллельным игровым/интерактивным трафиком.

**Критерий PASS:** несколько независимых потоков действительно распределяются между WAN по заданной политике, счётчики подтверждают распределение, суммарная скорость и нагрузка документированы.

## 12. Этап J — ECM/NSS и policy-rule changes

Это отдельный критический этап. Наличие NSS-пакетов в образе не является подтверждением offload.

До включения v2 ECM patch:
- взять исходный ECM archive из pinned Makefile;
- проверить SHA-256;
- сопоставить API и lifecycle с Linux 6.18;
- проверить notifier callback, atomic context, workqueue, register/unregister и teardown;
- проверить patch dry-run, затем compile package.

На стенде сравнить stock ECM и patched ECM:
- изменение policy rules;
- маршруты-first и rules-first порядок восстановления;
- IPv4 routed/NAT;
- routed IPv6 только при наличии рабочего IPv6;
- PPPoE/DHCP/static WAN по доступной топологии;
- restart mwan3;
- cable pull и восстановление;
- повторные изменения правил под трафиком.

Снимать:
- kernel logs;
- ECM/NSS counters;
- throughput и CPU;
- число активных flows;
- потери/паузы трафика;
- сообщения notifier registration и ошибки unregister/workqueue.

Дополнительный NSS / flow-offloading контроль по upstream Issue #62:

- Сохранить исходные значения `flow_offloading` и `flow_offloading_hw` отдельно
  (`uci show firewall | grep -E 'flow_offloading(_hw)?'`).
- Не включать firewall flow offloading поверх NSS как дополнительный
  "ускоритель". Upstream maintainer рекомендует оставить его выключенным;
  сообщения о reboot loop при WAN ещё не доказывают причинность настройки.
- На втором RD03v2 сравнивать настройки только по одной переменной за прогон.
  Перед подключением WAN включить netconsole на отдельный проводной порт.
- Во время обычного NAT и policy-routed traffic снимать `nss-status`,
  active ECM counters, CPU, per-WAN packet/byte counters и kernel log.
- Отличать программный flowtable от NSS datapath и от конкретной UCI-настройки
  hardware flow offloading. Не использовать сторонний UI label как доказательство.


**Дополнительная concurrency-проверка ECM-06:** детерминированно подать FIB ADD/DEL после worker snapshot и во время `ecm_db_connection_defunct_ip_version()`. Подтвердить, что callback сразу закрывает gate соответствующего семейства, pending event обрабатывается следующим drain-loop pass, а gate не открывается до пустого pending snapshot под RTNL. Отдельно проверить initial replay/retry без RTNL, а также событие между успешным register_fib_notifier() и readiness arm.

**Критерий PASS:** патч компилируется для точного kernel/feed pin, notifier регистрируется и корректно снимается, нет deadlock/oops/warnings, stale accelerated flows не оставляют трафик на ошибочном WAN, slow-path/re-acceleration измерены.

Дополнительно: event injection во время активного worker pass не должен приводить к повторному открытию stop gate до обработки всех ожидающих FIB событий.

## 13. Этап K — AmneziaWG/WireGuard и SQM

Проверять после базового WAN/mwan3/NSS:

- handshake и endpoint reachability;
- DNS внутри и снаружи туннеля согласно политике;
- split/full tunnel;
- поведение при failover;
- MTU/MSS и fragmentation;
- throughput и CPU;
- отдельные NSS/ECM counters для обычного NAT и туннеля;
- работа SQM на выбранном интерфейсе и влияние на latency.

Не объявлять AWG-трафик NSS-ускоренным без измеренного подтверждения. VPN throughput может быть CPU-bound.

## 14. Этап L — стабильность и восстановление

Минимум:
- повторные переключения WAN в обе стороны;
- повторные restart mwan3;
- длительная передача;
- одновременная нагрузка Wi-Fi и Ethernet;
- перезагрузка;
- проверка памяти и системного журнала;
- проверка recovery procedure на стендовом устройстве.

Дополнительные upstream RD03v2 regression cases (#63–#65):

- **Wi-Fi 2.4 GHz HE20:** сравнить HE20 и HT20 на нескольких классах клиентов
  (включая Intel AX201 и современный телефон). Снимать station TX/RX bitrate,
  retries/failures, channel busy time, LAN-only iperf3 в обоих направлениях,
  Internet throughput и latency under load. Не форсировать HT20 глобально:
  upstream follow-up показал, что результат зависит от клиента.
- **dnsmasq DNS/DHCP UDP:** на вторичном стенде под контролируемой нагрузкой
  записать `/proc/net/udp`, `Udp: RcvbufErrors` из `/proc/net/snmp`,
  `ss -uanp`, dnsmasq version/config, MemAvailable и kernel log. Сначала
  проверить штатные настройки; нестандартные socket buffer values вводить
  только как отдельную переменную. Не добавлять автоматический restart
  dnsmasq в production image без воспроизводимого теста.
- **Q6/QCN6122 soak:** сохранять remoteproc/Q6 assert log, watchdog receipts,
  Wi-Fi client probes и uptime. Поскольку upstream Issue #65 описал один
  recoverable assert примерно после 9.5 суток, целевой soak для этого риска
  должен быть не короче 14 суток либо явно помечаться как более короткий
  предварительный тест.


Зафиксировать продолжительность теста, условия окружающей среды и все неожиданные reboot/thermal/memory события. Длительность теста должна быть названа в отчёте, а не обозначена общим словом «долго».

**Критерий PASS:** за установленный период нет необъяснимого reboot, kernel panic/oops, утечки памяти, необратимой потери WAN/LAN/Wi-Fi или невозможности recovery.

## 15. Warface / low-latency сценарий

Для игрового трафика приоритет — стабильность, а не максимальный throughput.

Сравнить на одинаковом клиенте и одинаковой последовательности:
- stock baseline;
- WAN1 only;
- WAN2 only;
- failover profile;
- balanced profile, если он нужен;
- VPN profile, отдельно.

Для каждого режима записать median, p95/p99 RTT, jitter, packet loss, spikes, загрузку CPU и реальные route/interface counters. Измерять и idle, и под нагрузкой (bufferbloat). Не переключать WAN на каждый одиночный скачок ping: использовать hysteresis/hold-down и проверять flapping.

## 16. Шаблон отчёта тестового прогона

```text
Run ID:
Date/time/timezone:
Device hardware revision:
Firmware tag:
Git commit SHA:
OpenWrt/NSS upstream SHA:
NSS feed SHA:
ECM source SHA:
Kernel:
Feed pins:
Build workflow/run:
Image SHA-256:
Test stage:
WAN topology:
WAN encapsulation/MTU:
IPv4/IPv6:
NSS/ECM state:
mwan3 policy:
Test duration:

Expected result:
Actual result:
PASS / FAIL / NOT TESTED / INCONCLUSIVE:
RTT median / p95 / p99:
Jitter:
Packet loss:
Throughput down/up:
CPU / RAM:
NSS/ECM counters:
Relevant ip rule / route snapshots:
Kernel/system log:
Unexpected reboot or instability:
Artifacts/logs:
Recovery result:
Next action:
```

Перед публикацией удалить из логов публичные IP, ключи, пароли, MAC-адреса и прочие идентификаторы, если они не нужны для воспроизведения.

## 17. Gate перед публичным релизом

Релиз запрещён, пока не выполнено всё необходимое:

- build и `verify-v2.sh` — PASS;
- образ проверен по содержимому, target и SHA-256;
- постоянный ключ подписи надёжно управляется владельцем;
- package repository опубликован и проверен;
- installer/recovery процедура соответствует RD03v2;
- первичная загрузка на стендовом RD03v2 — PASS;
- WAN1/WAN2 отдельно — PASS;
- firewall4/mwan3 failover — PASS;
- NSS/ECM фактическое ускорение — измерено;
- ECM rule-change tests — PASS либо ограничение явно задокументировано;
- AmneziaWG/SQM — проверены или явно помечены NOT TESTED;
- release notes и manifest не скрывают ограничений.

До прохождения этого gate образ остаётся экспериментальной сборкой. Основной домашний маршрутизатор не использовать в качестве первого тестового устройства.
