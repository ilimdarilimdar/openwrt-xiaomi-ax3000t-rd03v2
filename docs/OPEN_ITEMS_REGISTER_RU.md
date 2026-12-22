# Реестр незакрытых задач — Xiaomi AX3000T RD03v2

**Назначение:** единый список того, что осталось проверить, исправить, спроектировать или осознанно отложить. Это рабочий журнал, а не обещание готовности прошивки. Каждая задача закрывается только по CI, логу или протоколу стендового теста.

**Дата ревизии:** 2026-12-22
**Репозиторий:** `ilimdarilimdar/openwrt-xiaomi-ax3000t-rd03v2`
**Рабочая ветка:** `work/rd03v2-dualwan-mwan3-baseline`
**Устройство:** только Xiaomi AX3000T RD03v2 / Qualcomm IPQ5018. Не переносить выводы и образы на RD03/RD23 MediaTek.

## Текущая контрольная точка — 2026-12-22

- **Публикация package repository (P2, guard добавлен):** `tools/publish-repo.sh` раньше делал `git add -A` в Pages worktree без проверки чистоты. Существующие staged/unstaged/untracked изменения могли попасть в локальный release commit вместе с пакетами. Теперь скрипт требует зарегистрированный worktree именно текущего проекта на ветке `gh-pages` и чистое состояние; единственное допустимое untracked исключение — создаваемый скриптом `.nojekyll`. Перед локальным staging и Pages commit дополнительно выполняется полный `verify-artifacts.py packages`, проверяющий signed index, совпадение package identities/metadata и kernel dependencies. Проверка guard на временном Git worktree: fresh `.nojekyll` state PASS; добавление unrelated untracked file приводит к отказу. Полный publish flow и CI не запускались.
- **Последние code commits:** `f726b56341860f51b1b478dd317b254e272be045` (`refactor: use one complete package verification pass`), `9ad2848625f778fffe695a097f0eebe29186a9c4` (`fix: share strict legacy stamp validation`). Последний test commit: `9f77b5ea82a81a9c24da6babc776e0f929a2e878`; verifier blob `98a1e728cce144495f14350676aebf4c8051574c`, test blob `a0a96410802fd8d3281c58c362dc674d43f44e50`, publish blob `8d18a8534f619b9050409142877937afc9f222ee`.
- **Новый release-verifier finding (P1, исправление внесено):** `tools/verify-artifacts.py` разбирал только legacy assignment stamp (`RD03V2_TAG='…'`), тогда как `release-stamp-v2.py` уже записывает JSON. `verify_release()` затем обращался к `RD03V2_BASE` и `RD03V2_REPO`, которых JSON parser не возвращал. Это блокировало бы `mkrelease-v2.sh` на стадии `verify-v2.sh --release` и ломало бы downstream `published/device` checks. Исправление: verifier теперь валидирует JSON через общий schema validator, нормализует поля в совместимый внутренний mapping и сохраняет чтение legacy stamp без shell evaluation. Добавлены тесты JSON, legacy HTTP и duplicate JSON keys в `tools/test-release-stamp-v2.py`. **Полный unittest/CI пока не запускался**; это source-level fix, не подтверждённый release PASS.
- **Текущие code/test commits:** `f726b56341860f51b1b478dd317b254e272be045` (`refactor: use one complete package verification pass`), `a116ea3cac319f0478e43889b5919b3aeabf6adf` (`fix: guard package publication worktree`), `9ad2848625f778fffe695a097f0eebe29186a9c4` (`fix: share strict legacy stamp validation`) и `9f77b5ea82a81a9c24da6babc776e0f929a2e878` (`test: fix legacy stamp fixture line endings`). Текущие blob SHA: verifier `98a1e728cce144495f14350676aebf4c8051574c`; test blob `a0a96410802fd8d3281c58c362dc674d43f44e50`.
- **Последние code/test commits:** `f726b56341860f51b1b478dd317b254e272be045` (`refactor: use one complete package verification pass`), `9ad2848625f778fffe695a097f0eebe29186a9c4` (`fix: share strict legacy stamp validation`) и `9f77b5ea82a81a9c24da6babc776e0f929a2e878` (`test: fix legacy stamp fixture line endings`). Предыдущие URL whitespace commits: `4c51d28` и `5d523b7`. Live HEAD читать непосредственно перед работой.
- **Промежуточный audit commit:** `1d4786d4846545fb0a5555586d7ec02f277651cc` — README warning, исправление комментария feed-overlay и обновление реестра.
- **Изменения после workflow revision `2e33768bf68295c674fd8b657241d029ab338460`:** GitHub compare на момент аудита до документационной коррекции показывал 20 коммитов. Это были не только документационные изменения: обновлены `build.sh`, `tools/finish-build-v2.sh`, `tools/mkrelease-v2.sh`, `tools/publish-repo.sh`, `tools/stamp-release-v2.sh`, `tools/verify-v2.sh` и workflow; добавлены JSON release-stamp parser, prepared-tree manifest и их regression tests. ECM patch 9002, `tools/test-ecm-fib-rule-patch.sh` и Kconfig в этом диапазоне не менялись.
- **Release metadata:** новый writer создаёт неисполняемый JSON stamp; URL/tag/schema валидируются. Legacy shell-format stamp разбирается как обычный текст, без `source`/eval. `tools/test-release-stamp-v2.py` содержит проверки инъекций и некорректных URL.
- **Release URL validation (P2, fixed in current audit):** Python 3.12 `urllib.parse.urlsplit()` removes leading ASCII spaces as well as selected control characters before parsing. Previously a URL with a leading space could pass validation while the original value was written verbatim to `distfeeds.list`. The validator now rejects all whitespace plus ASCII C0 controls/DEL before parsing. Regression cases cover leading/trailing spaces and embedded LF/CR/TAB. The validation logic was manually exercised against these cases; the repository unittest suite and CI have not yet run on these commits. This is a configuration-validation defect, not shell-code execution.
- **Prepared-tree integrity:** перед продолжением сборки `finish-build-v2.sh` проверяет внешний manifest формата 2. Он фиксирует Git HEAD/status/diff и неигнорируемые untracked-файлы исходного дерева, проекта и feeds, feed package symlinks, важные control files и содержимое `tmp/`. `tools/test-prepared-tree-v2.py` проверяет изменения конфигурации, исходников, feeds, symlinks, generated metadata и самого корня `tmp`. Это fingerprint описанных входов/состояния, а не утверждение, что каждый build output каталога OpenWrt побайтно заморожен.
- **Подключение тестов к CI:** Static checks вызывают `test-release-stamp-v2.py`, `test-prepared-tree-v2.py` и `test-nfc-logging.py`. `test-package-verifier.py` запускается в full-build job после сборки и создания подписанного package index, где доступны необходимые артефакты и временный CI signing key. Следовательно, прежнее замечание об отсутствии этих тестов в workflow устарело.
- **ECM candidate:** текущий patch blob `86454d5c8f8d786f2694f5ec2068141fa9e732a6` — 9 файловых секций, 22 hunks. Regression harness commit/blob `97b617567a33d2384cbadd2029298ce12bf34c2d` / `0f93bcfb33ec656ff28bf6ea091ef98aa09bfa05`, 1,162 строк. Они не менялись в 20 коммитах после workflow revision `2e33768` (счётчик зафиксирован до документационной коррекции); однако отсутствие изменений не заменяет свежую проверку на текущем HEAD.
- **CI на актуальной ревизии ветки:** после run #129 новых Actions runs не обнаружено. Для последнего code/test commit `5d523b7...` GitHub API возвращает 0 push workflow runs и 0 commit statuses. Причина отсутствия запуска не установлена. Последующие commits меняют только Markdown/docs и исключены из push workflow через `paths-ignore`. Последний видимый run — #129 от 2026-11-15 на SHA `e398b3f598b6b4adcabd2e7d99fc5b2c7ce4991b`, conclusion `cancelled` до jobs. #127 прошёл Static/PREPARE_ONLY на более старой ревизии, но full-build прервался с exit 143; #124 собрал более старый ECM/image, а final `verify-v2` завершился FAIL. Workflow имеет state `active`, но наличие тестов в YAML не означает их выполнение на текущем HEAD.
- **Исторический PREPARE_ONLY run #127 (точный результат по job log):** SHA `faa82e243e429d6754d313e4d2082b44ed20b4a5`, 2026-11-15 22:56 UTC. Static checks и PREPARE_ONLY завершились успешно. Архив ECM с ожидаемым SHA256 `a4d5f4c4a6c4bfac3ded4af993c88249f7afc4444ed78368f367eda4ef231886` проверен (`OK`); версия patch 9002 на том SHA применилась к чистому QSDK; вся серия из 32 ECM-патчей применилась; source/lifecycle guards прошли. Важно: тогда patch имел 19 hunks; нынешний blob `86454d5c8f8d786f2694f5ec2068141fa9e732a6` имеет 22 hunks и изменялся после #127. Поэтому #127 — реальное подтверждение старой редакции, не текущего blob.
- **Исторический full-build #124:** SHA `bb3d25b8d80844cd32d5bb71ec1bb090f286bc10`. PREPARE_ONLY и ECM preflight прошли; старая версия ECM скомпилирована, `ecm.ko` попал в образ, строка FIB notifier найдена в модуле, образы созданы. Финальный `verify-v2` завершился тремя ошибками: watchdog scenario summary и два ECM fingerprint false-negative после `AUTOREMOVE`. Это не ошибка компиляции ECM.
- **Текущий AUTOREMOVE-aware verifier:** `verify-v2.sh` теперь проверяет наличие реального `ecm_db/ecm_db.c`, а не только каталога сборки. Если исходники удалены, требует `CONFIG_AUTOREMOVE=y` и побайтное совпадение патчей в подготовленном NSS feed; отдельно проверяет FIB marker в собранном `ecm.ko`. Исправления внесены после #124, но полный `verify-v2` с ними не запускался.
- **Текущий watchdog harness:** после #124 изменены BusyBox applet stubs и передача каталога stubs (`f372d519`, `0d2aeadb`). #127 прошёл только Static/PREPARE_ONLY; его full-build был отменён до runtime watchdog suite. Исправление пока не имеет подтверждённого полного runtime PASS.
- **Linux notifier API review:** upstream Linux v6.18 `fib_notifier.c` использует `atomic_notifier_head` и `atomic_notifier_call_chain()`; initial FIB dump идёт под RCU до успешного включения notifier; `kernel/notifier.c` вызывает `synchronize_rcu()` в `atomic_notifier_chain_unregister()` даже если unregister вернул `-ENOENT`. В `net/core/fib_rules.c` live ADD/DEL notifier вызывается после `ASSERT_RTNL_NET(net)`, поэтому RTNL-сериализация worker соответствует контексту живых изменений правил. Это подтверждает общие предпосылки atomic callback и teardown, но не заменяет проверку точного QSDK kernel tree, полного lock-order call graph и lockdep. Источники: [fib_notifier.c](https://github.com/torvalds/linux/blob/v6.18/net/core/fib_notifier.c), [fib_rules.c](https://github.com/torvalds/linux/blob/v6.18/net/core/fib_rules.c), [notifier.c](https://github.com/torvalds/linux/blob/v6.18/kernel/notifier.c).
- **CI на текущем code/test checkpoint:** workflow `RD03v2 validation` активен; после run #129 новых запусков нет. Для commit `5d523b7...` отсутствуют push workflow run и commit status; причина не установлена. Последующие docs-only commits исключены из push workflow через `paths-ignore`. Workflow поддерживает ручной `workflow_dispatch`; запускать сначала с `full_build=false`, затем после успешного preflight — с `true`.
- **Контроль ветки:** GitHub API показывает `protected=false`, branch protection disabled, required status checks отсутствуют. Это не ошибка исходников, но означает, что ветка не защищена от продвижения непроверенного HEAD. После изменения tooling нужно получить реальный CI result на текущем SHA.
- **Ручной запуск:** workflow поддерживает `workflow_dispatch` с boolean `full_build`: сначала запуск с `false` для Static + PREPARE_ONLY, затем с `true` для полного build + `verify-v2`. Подключённый GitHub toolset предоставляет чтение/запись файлов, но не dispatch Actions; запуск выполняется через GitHub Actions UI.
- **NOT TESTED на текущем HEAD:** успешный свежий Actions run; fresh exact-source apply текущего ECM patch и полной 32-patch feed queue; C compilation текущего ECM; final `verify-v2`; fault injection; lockdep/KASAN; runtime ECM load/unload; firewall4/mwan3 на двух реальных WAN; conntrack marks; NSS counters/throughput; latency/loss; Warface и hardware soak.
- Основной роутер остаётся на stock MiWiFi. CI artifacts используют временный P-256 key и `example.invalid`; это тестовые артефакты, не installable release, их нельзя прошивать.

## Историческая контрольная точка — 2026-11-17

> Следующий раздел сохраняет результаты того дня. Указанная там фраза о том, что после bcd83 были только документационные коммиты, впоследствии оказалась неверной: позже менялись patch 9002 (d2c5ee / 108072 / da638), harness (97b617), build helper (9724) и validation workflow (2e337). Современные статусы приведены в верхнем блоке; старые PASS относятся только к старым blob SHA.



- Рабочая ветка: work/rd03v2-dualwan-mwan3-baseline.
- Source implementation `16193bfb29eecca103a370270458a779403ac619`; patch-envelope repair `f9f33b314ef11ad42037ad81de18e05f6e0e11f3`; current test-harness/code-test HEAD `bcd83fd99867237b205804cb91e9c711086e662f`; patch blob `3dbe8c97bdab7ee7452fc49b4ae77580788ef659`; current test-harness blob `4ace8bf4feed3a2fed02103a9707660ab7054526`. Exact NSS feed pin `57c0fa18f847f6cb23992ff3493c6a9131246f4c`; qca-nss-clients source version `51be82d`; preflight scans both qca-nss-clients and qca-nss-drv Makefiles.
- После контрольной точки bcd83 последовали не только документационные коммиты: были изменены teardown/hunk metadata в patch 9002, harness, build helper и workflow. Их точные SHA и текущий validation status зафиксированы в верхнем блоке; повторная проверка не выполнена.
- Candidate 9002 закрывает per-family gate непосредственно в atomic callback на первом ADD/DEL событии, использует readiness barrier для initial FIB replay, drain-loop worker, RTNL-serialized final gate release и teardown cleanup.
- Callback закрывает gate до публикации pending bit. Повторные события coalesce и не увеличивают temporary-stop counter повторно. Во время initial register_fib_notifier replay callback не queue-ит worker; после успешного return caller выставляет ready и ставит один worker.
- Worker обрабатывает pending IPv4/IPv6 bits циклом и открывает gates только после пустого pending snapshot под per-net RTNL. Teardown disarm-ит queueing, unregister-ит notifier, drain/cancel-ит work и очищает остаточные gated/pending state.
- Это source candidate, а не подтверждённое runtime-исправление. Exact QSDK archive hash/apply, полная отсортированная 32-patch queue и статические source/lifecycle guards **PASS** в standalone preflight. C compilation, fault injection, lockdep/KASAN и runtime stress не выполнялись. Порядок RTNL → ECM frontend spinlock ещё должен быть подтверждён lockdep.
- Последний известный GitHub Actions run — #129, отменён до jobs. #127 прошёл Static/PREPARE_ONLY, но full-build прерван runner shutdown (exit 143). #124 — последняя сборка с образами; она собрала старую версию ECM, а final verify-v2 завершился FAIL. Новый standalone preflight не является Actions run.
- Read-only GitHub API snapshot (2026-11-17): для нового code/test HEAD `bcd83fd99867237b205804cb91e9c711086e662f` нет workflow run и нет commit status. Последний ранее наблюдавшийся run #129 отменён до создания jobs. API не раскрывает причину отсутствия нового запуска. Manual dispatch не выполнялся.
- NOT TESTED: C compilation, initial replay/retry, injected IPv4/IPv6/FIB registration failures, worker churn stress, module load/unload, firewall4/mwan3 failover, conntrack marks, NSS datapath, throughput/RTT/loss, game traffic, soak и recovery.
- Основной домашний роутер остаётся на stock MiWiFi. CI-образы используют временный P-256 key и example.invalid; это не installable release и их нельзя прошивать.

## Историческая оценка зрелости проекта — 2026-11-17

**Инженерный прогресс: 44%. Готовность к установке как пользовательского релиза: около 10%.**

Оценка — взвешенная инженерная модель, а не процент строк кода или число тестов:

| Область | Вес | Выполнено в области | Вклад |
|---|---:|---:|---:|
| Унаследованная платформа RD03v2/NSS | 15% | 100% | 15,0 п.п. |
| Собственные source/config изменения Dual-WAN и ECM | 35% | 68% | 23,8 п.п. |
| Сборка и CI на актуальной ревизии | 20% | 25% | 5,0 п.п. |
| Runtime Dual-WAN, FIB notifier и NSS datapath | 15% | 0% | 0 п.п. |
| Аппаратные измерения, latency/loss и стабильность | 10% | 0% | 0 п.п. |
| Подписанный релиз, repository и recovery-процедура | 5% | 10% | 0,5 п.п. |
| **Итого** | **100%** |  | **44,3% (округлено до 44%)** |

Унаследованная платформа уже имеет отдельные результаты upstream build/hardware validation. Эти результаты не засчитываются как проверка новых Dual-WAN/ECM изменений. Текущая gate-first/drain-loop версия patch 9002 новее исходников, собранных в CI #124, и пока не прошла повторный apply/compile/verify. Поэтому 44% означает завершённость инженерной работы, а не готовность безопасно прошивать устройство.

## 1. Краткий итог аудита

Проект находится в состоянии **экспериментальной source/build baseline**, а не готовой прошивки Dual-WAN/NSS для установки.

Подтверждено:
- В конфигурацию добавлены `mwan3` 2.12.5, `luci-app-mwan3`, nft-backed iptables/ip6tables/xtables, ipset и требуемые расширения.
- В активном feed-overlay есть ECM patch 9001 и отдельный RD03v2/QSDK 14.0 patch 9002 для FIB policy-rule ADD/DEL.
- CI #123/#124 подтвердили применение и сборку предыдущей реализации patch 9002 на hash-verified QSDK source после полной сортированной очереди из 32 ECM-патчей. Текущие изменения транзакционного rollback появились позже и ещё не прошли повторный CI.
- CI #124 собрал предыдущую версию `qca-nss-ecm`, включил `kmod-qca-nss-ecm` в rootfs, создал sysupgrade и initramfs-factory images; FIB notifier marker найден внутри image `ecm.ko`; rootfs содержал 223 пакета. Это не компиляция текущего транзакционного rollback patch.
- CI #127 прошёл Static checks и PREPARE_ONLY, включая ECM preflight и ordered 32-patch queue.

Не подтверждено:
- Финальный `verify-v2` на актуальном code/test HEAD.
- Повторный полный build после исправлений watchdog и AUTOREMOVE verifier.
- Runtime загрузка/выгрузка ECM и реальная регистрация notifier.
- Работа nft-compatible mwan3 на firewall4 и реальный failover двух WAN.
- Сохранение/поведение существующих conntrack-сессий, fwmark/NSS acceleration.
- Производительность, задержка, потери и стабильность под нагрузкой на реальном RD03v2.
- Готовый подписанный release/repository и проверенная процедура установки/отката именно этого экспериментального Dual-WAN baseline.

**Критически важно:** CI #124 завершился FAIL на финальном verifier. CI #127 был прерван runner shutdown с кодом 143 до получения compile/final-verifier результата; его preflight проверял старую редакцию 9002 с 19 hunks. CI #128/#129 отменены до создания jobs. Для code/test HEAD `bcd83fd99867237b205804cb91e9c711086e662f` нет нового run/status. Отдельный актуальный standalone preflight теперь PASS: exact QSDK archive hash/apply, полная 32-patch очередь и source/lifecycle guards. C compile и runtime fault injection не выполнялись. CI-образы используют временный P-256 ключ и `example.invalid`, не являются установочными релизами. Основной домашний роутер остаётся на stock MiWiFi.

## 2. CI: точное состояние и что запускать дальше

| Run | SHA | Результат |
|---|---|---|
| #124 | `bb3d25b8` | Static/PREPARE_ONLY и ECM preflight PASS; qca-nss-ecm compiled; оба типа образов созданы; final verify-v2 FAIL: watchdog 20 PASS / 26 FAIL и два false-negative ECM fingerprints после AUTOREMOVE |
| #125 | `f372d519` | Static остановился на `git diff --check`: дополнительная пустая строка в конце handoff; остальные jobs skipped |
| #126 | `0d2aeadb` | Та же whitespace-проблема; остальные jobs skipped |
| #127 | `faa82e24` | Static PASS и PREPARE_ONLY PASS; full-build начал `./build.sh`, но runner получил shutdown, exit 143; compile и verify-v2 не подтверждены |
| #128 | `e7846a1` | Cancelled до создания jobs |
| #129 | `e398b3f` | Cancelled до создания jobs |

Исторический коммит `49d3579` добавил обязательную проверку `CONFIG_AUTOREMOVE=y` перед принятием fallback по копиям патчей в feed. Это изменение ещё не получило завершённой full-build проверки.

### CI-01 — Получить завершённый full CI на code/test HEAD

**Приоритет:** P0 — блокирует любые заявления о завершённой сборке и переход к прошивке.

**Текущий статус на 2026-12-22:** актуальный HEAD см. в live ref ветки выше. ECM patch blob `86454d5c8f8d786f2694f5ec2068141fa9e732a6` и harness commit/blob `97b617567a33d2384cbadd2029298ce12bf34c2d` / `0f93bcfb33ec656ff28bf6ea091ef98aa09bfa05` не менялись после checkpoint `2e33768`. Release-stamp/prepared-tree/NFC tests добавлены в Static job, package-verifier negative tests — в gated full-build job. Однако после run #129 не обнаружено нового Actions run; fresh exact-source apply, полная 32-patch queue, `bash -n` текущего ECM harness, C compilation, full `verify-v2` и runtime fault injection **NOT TESTED на актуальной ревизии ветки**.

Действия:
1. Maintainer должен повторно включить Actions в UI репозитория. После этого запустить manual dispatch на точном branch ref: сначала `full_build=false`, затем `true`. Не создавать пустые или документационные коммиты ради запуска.
2. Проверить все jobs: Static, PREPARE_ONLY, ECM preflight, полный `qca-nss-ecm` build, image generation и final `verify-v2`.
3. Сохранить build-log artifact и PREPARE_ONLY artifact; записать SHA, run ID, runner outcome и все PASS/FAIL.
4. Если runner снова остановится с 143, выяснить причину завершения отдельно от ошибок компиляции; не классифицировать это как source failure.

**Критерий закрытия:** успешный полный workflow на текущем code/test SHA, ноль FAIL в `verify-v2`, доступные и разобранные логи/артефакты. PREPARE_ONLY PASS или одна лишь компиляция не закрывают этот пункт.

### CI-04 — Добавить и проверить безопасный ручной запуск полной валидации

**Приоритет:** P1; снимает необходимость в искусственном source-коммите, когда нужно проверить неизменившийся code/test SHA.

Workflow уже обновлён: добавлен `workflow_dispatch` с boolean input `full_build`. Значение `false` (default) должно запускать только Static + PREPARE_ONLY; `true` — также full-build + `verify-v2`. Ручной запуск из любого ref, кроме `work/rd03v2-dualwan-mwan3-baseline`, отклоняется. Обычный push-trigger с `[full-build]` сохранён.

**Ограничение на текущей проверке (API snapshot 2026-12-22):** для актуальной ревизии рабочей ветки нет нового workflow run или commit status; после #129 видимых запусков нет. Последний run #129 относится к SHA `e398b3f...` и отменён до jobs. Workflow API показывает `active`; ручной `workflow_dispatch` доступен в GitHub UI, но подключённый GitHub toolset не предоставляет действие для dispatch. Наличие тестов в YAML подтверждает их подключение, но не выполнение на актуальной ревизии.

**Критерий закрытия:** после повторного включения Actions выполнить реальный manual dispatch с `full_build=false` и подтвердить, что full-build job пропущен; затем выполнить `true` и подтвердить full-build + final `verify-v2`. Сохранить run IDs и результаты. Существующие safeguards — ephemeral P-256 key, `example.invalid`, отсутствие публикации образов — должны остаться.

### CI-02 — Подтвердить исправленный watchdog

**Приоритет:** P0.

В #124 из 46 watchdog scenarios прошло 20, 26 упало, потому что BusyBox applet dispatch обходил PATH stubs. Коммиты `f372d519` и `0d2aeadb` добавили absolute-stub dispatch и передачу `WD_TEST_STUB_DIR`. В #127 статические проверки прошли, но runtime suite не запускалась из-за прерванного full-build.

Дополнительно:
- Сейчас `verify-v2.sh` запускает watchdog scenario suite через `--env host`.
- `tools/test-watchdog.sh` поддерживает также `--env target` с image BusyBox через qemu, но этот путь не включён в final verifier.
- Init lifecycle suite в текущем verifier запускается host Python/shell path. Следует оценить запуск target BusyBox варианта.

**Критерий закрытия:** все сценарии host BusyBox PASS; target BusyBox suite либо добавлен в verifier и PASS, либо документированно обосновано, почему target path не является gate. Никаких вызовов реальных host hardware applets из тестового режима.

### CI-03 — Подтвердить AUTOREMOVE-aware ECM verifier

**Приоритет:** P0.

Старый verifier принимал наличие каталога build_dir за наличие patched ECM source, хотя `CONFIG_AUTOREMOVE=y` мог удалить файлы внутри. Исправление `e7846a1` проверяет реальный `ecm_db/ecm_db.c`; при его отсутствии сверяет exact patch bytes в подготовленном NSS feed. Исторический коммит `49d3579` дополнительно требует в итоговом `.config` ровно `CONFIG_AUTOREMOVE=y`.

**Критерий закрытия:** full build на актуальном code/test SHA проходит обе ветви verifier logic без false positive/false negative; итоговые image/module checks проходят.

## 3. ECM/NSS: незакрытая техническая проверка

### ECM-01 — Разобрать GNU patch fuzz для patch 9002

**Приоритет:** P1.

В compile log CI #124 GNU patch сообщил fuzz 1–2 на нескольких hunks patch 9002:
- `ecm_db/ecm_db.c`: hunks #1/#2/#4, fuzz 1/1/2;
- `ecm_init.c`: hunks #2/#4, fuzz 1/2, включая insertion в `ecm_exit()`.

Это не доказывает ошибочное применение: CI #123/#124 source guards подтвердили notifier stop в `ecm_exit()`, перед conntrack/frontend teardown; фактическая компиляция #124 завершилась. Но чистое применение желательно.

**Действия:** сравнить каждый fuzz hunk с pinned QSDK 14.0 source, расширить контекст там, где возможно, повторить ровно OpenWrt `patch -f -p1` на чистом source и после полной feed queue. Не менять patch semantics только ради нулевого fuzz.

**Критерий закрытия:** либо patch применяется без fuzz и проходит прежние lifecycle guards, либо сохраняется обоснование конкретного fuzz с exact applied-source excerpts и regression assertions.

### ECM-02 — Runtime load/unload и регистрация FIB notifier

**Приоритет:** P1; выполнять только после CI-01–CI-03.

На втором RD03v2 проверить:
- загрузку ECM и фактическую строку регистрации notifier в kernel log;
- поведение при ошибке `register_fib_notifier()` и чёткий warning;
- нормальную выгрузку, init unwind и повторную загрузку;
- отсутствие kernel oops, lockdep warning, hung workqueue и зависания teardown;
- состояние NSS/ECM до/после операции.

Строка marker в `ecm.ko` доказывает наличие кода при компиляции, но не успешную runtime-регистрацию на плате.

**Критерий закрытия:** повторяемые load/unload/reload циклы без ошибок, notifier register/unregister подтверждены логом, состояние datapath и counters сохранено.

### ECM-03 — FIB notifier initial replay и churn stress

**Приоритет:** P1.

Linux 6.18 `register_fib_notifier()` сначала выполняет initial FIB dump и replay существующих rules как ADD. Patch 9002 не отличает replay от live ADD; возможен широкий defunct проход при инициализации ECM. Это не объявляется дефектом без измерений, но требует проверки.

Действия:
1. Загрузить ECM при обычных local/main/default IPv4/IPv6 rules и измерить число/время defunct.
2. Повторить reload при активных ускоренных потоках.
3. Организовать быстрое изменение правил во время notifier registration/retry.
4. Проверить 800 rule changes / 4.4 s как ориентир из v1 отчёта, но не переносить v1 PASS на v2.
5. Проверить pending-bit coalescing, повторное планирование worker, RTNL ordering, `synchronize_net()`, unregister + `cancel_work_sync()`.
6. Сохранить dmesg, lockdep, workqueue state, counters, CPU, RAM, throughput и latency.

**Критерий закрытия:** отсутствуют deadlock/oops/warnings и потерянные события; ускоренные flows инвалидируются ожидаемо; измерено окно slow-path/re-acceleration.

### ECM-04 — Проверить mark classifier в живом datapath

**Приоритет:** P1.

Pinned qca-nss-ecm Makefile включает `ECM_CLASSIFIER_MARK_ENABLE=y` для qualcommax. PREPARE_ONLY подтверждает target/package selection, но это не доказывает корректную работу fwmark/CONNMARK с mwan3 или фактический NSS offload.

**Критерий закрытия:** conntrack mark, policy rule, физический WAN egress и ECM/NSS counters совпадают для flows через WAN1 и WAN2; отдельно проверены flows, которые не должны ускоряться.

**NSS/IPsec metadata audit:** The project pins ADCDS/nss-packages at `57c0fa18f847f6cb23992ff3493c6a9131246f4c`. qca-nss-clients/Makefile pins client source `51be82d`; neither qca-nss-clients/Makefile nor qca-nss-drv/Makefile declares an IPSECMGR, XFRM or KLIPS KernelPackage. qca-nss-clients/Config.in defines derived NSS_NLIPSEC_ENABLE only as default y if NSS_DRV_IPSEC_ENABLE; qca-nss-drv/Config.in sets NSS_DRV_IPSEC_ENABLE default n. The driver Makefile disables the option when neither it nor kmod-ipsec is selected. The harness pins the feed and client source and scans both package Makefiles. It blocks seven selectors in y/m. This remains a static source/configuration guard; it does not replace runtime lockdep or prove absence of subscribers in other feeds.
**Harness de-duplication review:** Harness review (2026-11-17): commit `325ac7afd406fcf5a79207a1a1efaeeaad937d60` accidentally introduced a second copy of the source-preflight section. Exact comparison confirmed 759/759 duplicate lines. Commit `d81ab86289ccb0f917aacdf553264554208cc7f3` removes the redundant 760-line tail; `7a7df3c6228864ccc8f0a5245a637ebacee5b73e` removes a second redundant 27-line IPsec self-test. The final script is 1,175 lines; full-script `bash -n` passes. The committed standalone run also passes exact QSDK archive hash/apply, the full 32-patch series and source/lifecycle guards. A false-positive whole-file return-status grep was replaced by a function-scoped `ecm_db_init()` check with a negative control. This is a harness correction, not a firmware patch change.
### ECM-05 — Подтвердить транзакционный rollback при ошибках route/FIB notifier registration

**Приоритет:** P1; решение обязательно до аппаратного Dual-WAN acceptance.

Source revision `fb88ba4` исправляет fail-open и partial-init пути транзакционно. В `ecm_db_init()` результаты IPv4/IPv6 route notifier хранятся раздельно в `route_ret`; первая ошибка переносится в `ret` и не перезаписывается последующим вызовом. Флаги `ecm_db_ipv4_route_registered` и `ecm_db_ipv6_route_registered` устанавливаются только после успешной регистрации. Если одно семейство не регистрируется, `ecm_db_init()` вызывает `ecm_db_exit()`, который снимает только фактически зарегистрированное семейство, останавливает FIB worker и освобождает DB до возврата ошибки. FIB notifier регистрируется только после успешных route notifier; если он завершается ошибкой, DB также откатывается и `fib_ret` возвращается вызывающему коду.

Pinned QSDK 14.0 инициализирует ECM DB до IPv4/IPv6 packet frontends и conntrack notifier. Поэтому отказ notifier на этом этапе приводит к отказу загрузки ECM-модуля до включения его packet hooks, а не к оставлению частично работающего ECM/NSS datapath. Предыдущая схема с постоянно закрытыми frontend stop gates удалена.

**Что ещё требуется:** на точном QSDK archive проверить применение patch 9002 после полной сортированной ECM patch series; проверить raw `patch -f -p1` и offsets; собрать `qca-nss-ecm`; добавить/выполнить fault injection отдельно для IPv4 route notifier, IPv6 route notifier и FIB notifier; подтвердить first-error propagation, rollback только успешных notifier, drain worker, освобождение DB без leak/oops/deadlock и нормальную повторную загрузку модуля.

**Текущий статус:** transactional registration rollback и gate-first callback/drain-loop остаются candidate в patch 9002 (blob `86454d5c8f8d786f2694f5ec2068141fa9e732a6`). Current harness `0f93bcfb33ec656ff28bf6ea091ef98aa09bfa05` проверяет lifecycle и accepted `-ENOENT` diagnostic. Однако более поздние изменения patch/harness не прошли свежий exact QSDK archive apply/full 32-patch queue. C compilation, runtime fault injection, module load/unload, lockdep/KASAN и hardware validation **NOT TESTED**. ECM-05 остаётся открытым.

### ECM-06 — Gate-first FIB callback и drain всех pending worker passes

**Приоритет:** P1; source candidate реализован, validation gate открыт.

**Исходный риск:** один worker pass мог снять pending snapshot, выполнить defunct и открыть frontend gate, пока новое FIB rule событие уже поставило тот же work item повторно. Следующий pass начинался только после завершения текущего. Отдельно существовала задержка между callback и началом worker, когда новые flows могли попасть в ECM до закрытия gate.

**Candidate implementation в patch code commit 16193bfb29eecca103a370270458a779403ac619:**
1. Первый callback для IPv4/IPv6 атомарно устанавливает per-family gated-state bit и синхронно закрывает соответствующий frontend temporary-stop gate. Повторные события не увеличивают временный stop counter повторно.
2. Во время initial FIB dump/replay callback записывает pending/gated state, но не запускает worker, пока register_fib_notifier() не вернётся. После успешной регистрации WRITE_ONCE(ready, true) и один schedule_work() запускают обработку replay-событий.
3. Worker обрабатывает pending IPv4/IPv6 bits циклом. Gate остаётся закрытым между проходами. Открытие выполняется только после пустого pending snapshot под per-net RTNL, сериализованного с live FIB rule ADD/DEL callbacks.
4. Teardown disarm-ит queueing, снимает notifier, ждёт/cancel-ит work и под RTNL снимает остаточные pending/gated bits и temporary-stop refs.

 **Результат ручного аудита lock order — 2026-11-16:** exact pinned QSDK source commit `7894b769eeb64f1c44fde547a107a8b866997590` получен из source mirror; GitLab repository tree содержит 81 C-файл. Уточнение по объёму: это число файлов в дереве, а не утверждение, что каждый из 81 файлов был вручную загружен и полностью просмотрен. Прямой разбор выполнен для восьми `frontends/cmn/` translation units, где обнаружены захваты `ecm_ipv4_lock`/`ecm_ipv6_lock` (common, multicast, non-ported и ported для IPv4/IPv6), а также для `ecm_interface.c`, `ecm_db_connection.c`, `ecm_db.c`, `ecm_db_listener.c` и `ecm_notifier.c`. В восьми family-lock translation units прямых `rtnl_lock()`/`rtnl_net_lock()` acquisition или `ASSERT_RTNL*` нет. В `ecm_interface_register_nf_hook_wlan_device()` файла `ecm_interface.c` есть отдельный `rtnl_lock()`, без прямого захвата family lock в этом пути.

**Косвенный callback-путь проверен отдельно.** Некоторые ECM packet paths удерживают family lock при вызове `ecm_db_connection_add()`. Эта функция синхронно вызывает listener callbacks до возврата вызывающему коду. В штатном ECM DB зарегистрирован один listener: node/host/mapping callbacks равны `NULL`, connection callbacks ведут в `ecm_notifier_connection_added/removed`. `ecm_notifier_connection_added()` сначала проверяет `ecm_notifier_count` и при нуле возвращается до вызова atomic notifier chain. В PREPARE_ONLY artifact run #127 (`14185375390`, SHA-256 ZIP `5f29e8a7554d2dc035410eedd1fd92c0da615bed348e78ead910ace23c11e0d7`) итоговый `.config` содержит `# CONFIG_PACKAGE_kmod-ipsec is not set`, `# CONFIG_PACKAGE_kmod-ipt-ipsec is not set` и `# CONFIG_NSS_DRV_IPSEC_ENABLE is not set`. Pinned NSS feed также не содержит выбранного IPsec/XFRM kernel package. Поэтому известный внешний NSS IPsec XFRM notifier client не входит в текущий образ; его callback не является активным путём целевой конфигурации. При будущем включении IPsec/XFRM либо добавлении другого ECM notifier subscriber этот call graph необходимо перепроверить.

В `tools/test-ecm-fib-rule-patch.sh` guard усилен: он консервативно проверяет весь translation unit, если тот содержит family-lock acquisition, и запрещает в нём прямые RTNL acquisition/assertion calls. Его встроенные parser self-tests проверяют string/character literals, комментарии, альтернативную ветвь unlock, `ASSERT_RTNL` и вызов в другой функции того же translation unit; отдельно проверен чистый случай без RTNL. Дополнительный IPsec config predicate self-tests все три запрещённых symbols на synthetic `=m` и проверяет, что explicit `not set` не блокируется. Локально прогнан точный Python guard block: parser self-tests PASS, чистый source fixture PASS, synthetic alternate-branch inversion корректно обнаруживается. Отдельный `bash -n` и config tests PASS на фактическом `config.final.txt` run #127, на каждом из трёх synthetic `=m` и на disabled config. Это локальные тесты guard-фрагментов, не полный shell harness и не CI. Косвенные helper paths, runtime lockdep/KASAN и fault injection остаются NOT TESTED.

**Что нужно доказать:**
- exact QSDK archive apply и применение всей отсортированной 32-patch ECM feed series;
- корректность callback context: gate helper должен оставаться строго atomic-safe;
- отсутствие lock inversion при порядке RTNL → frontend spinlock (lockdep);
- корректность initial replay/retry и событий между регистрацией notifier и readiness barrier;
- детерминированные события после snapshot, во время synchronize_net(), во время DB defunct и перед final gate release;
- отказ IPv4/IPv6 route notifier и FIB notifier, unload во время pending work, repeated load/unload;
- C compilation и отсутствие oops/warnings/leaks/deadlock на аппаратном стенде.

**Критерий закрытия:** exact apply + full feed series + C compile PASS; source/fault tests PASS; lockdep/KASAN без ошибок; ни один family gate не открывается при pending events; module teardown не оставляет worker/gate reference.

**Текущий статус:** patch/test source candidate committed; CI, compile, fault injection и hardware runtime — **NOT TESTED**. ECM-06 остаётся открытым.

## 4. Dual-WAN/mwan3: функции и ограничения

### DW-01 — Runtime firewall4/nftables совместимость mwan3

**Приоритет:** P1; только на втором RD03v2.

Проверить при двух поднятых WAN:
- `iptables --version` и `ip6tables --version` выдают `nf_tables`;
- запуск mwan3 создаёт ожидаемые IPv4/IPv6 mangle chains и ipsets;
- `nft list ruleset` одновременно показывает firewall4 и xtables-managed таблицы;
- `mwan3 status`, `ip -4 rule`, `ip -6 rule`, все route tables соответствуют плану;
- restart/ifdown/ifup не ломает и не дублирует chains/sets.

**Критерий закрытия:** артефакты команд, firewall/nft snapshot, логи и повторные циклы подтверждают стабильную конфигурацию.

### DW-02 — Проверить оба вида failover и оба направления

**Приоритет:** P1.

Не смешивать два события:
- tracker `disconnected` может перестроить mangle policy, не удаляя route rules; patch 9002 может не получить FIB rule event;
- реальный netifd `ifdown`/cable pull удаляет routes/rules и может породить FIB ADD/DEL.

Проверить WAN1→WAN2 и WAN2→WAN1 отдельно; отдельно физический link loss и upstream health-check loss. Во время теста снимать `ip rule`, all routing tables, mwan3 status, conntrack marks, captures, ECM/NSS counters и kernel log.

**Критерий закрытия:** новые flows используют доступный WAN после каждого типа отказа и возврата; существующие flows классифицированы как сохранённые, разорванные или зависшие с точной причиной. Нельзя заявлять seamless migration без доказательства.

### DW-03 — Решить судьбу conntrack CLI и selective cleanup

**Приоритет:** P1 — архитектурное решение, реализация только после отдельного review.

Текущий образ не выбирает userspace `conntrack` CLI. `iptables-mod-conntrack-extra` — xtables/kernel extension, а не CLI. Patch 9002 не очищает и не переписывает conntrack marks. Selective WAN-mark cleanup **не реализован**.

Варианты:
- оставить это ограничением базового проекта и документировать потерю/разрыв existing flows;
- отдельно добавить pinned `conntrack-tools` 1.4.8 и безопасный hook, который валидирует mwan3 ID/mask и fail-closed удаляет только нужные entries.

Глобальный `flush_conntrack` не использовать как замену: он может оборвать несвязанные с отказавшим WAN соединения.

**Критерий закрытия:** принятое решение записано; если добавляется код — отдельные тесты IPv4/IPv6, правильного mwan3 mark/mask, отсутствующей утилиты и fail-closed. До этого feature остаётся NOT IMPLEMENTED.

### DW-04 — Проверить агрегирование, не путать его с bonding

**Приоритет:** P1.

mwan3 распределяет независимые flows/соединения и failover; он не объединяет два независимых WAN в один более быстрый TCP flow. Несколько parallel flows могут распределяться и дать суммарную загрузку двух линий. Для единого потока потребуется отдельная архитектура (например, MPTCP или туннель/серверный агрегатор), со своими endpoint, CPU, latency и NSS trade-offs.

**Критерий закрытия:** измерены single-stream и multi-stream отдельно; цель проекта явно фиксирует, достаточно ли aggregate throughput по параллельным потокам или требуется отдельный bonding/MPTCP design. Нельзя обещать удвоение скорости одного TCP-потока от mwan3.

### DW-05 — IPv4 и IPv6 отдельно

**Приоритет:** P1.

Конфигурация запрашивает `CONFIG_IPV6=y` и multiple routing tables; это не доказывает, что оба ISP дают рабочий IPv6. На стенде проверить IPv4 обязательно, IPv6 — только с реальным рабочим uplink/prefix. Отсутствие IPv6 зафиксировать как NOT APPLICABLE для WAN-теста, не как PASS.

**Критерий закрытия:** отдельные route/rule, tracker, firewall, failover и traffic evidence для каждого реально поддерживаемого family.

### DW-06 — Измерить скорость, задержку, NSS и game traffic

**Приоритет:** P1 после базового failover.

Снять baseline WAN1 only и WAN2 only, затем weighted multi-flow. Сравнить NSS on/off, CPU, RAM, counters, p50/p95/p99 RTT, jitter, loss и throughput. Под игровой нагрузкой оценить, не ухудшает ли balancing ping и стабильность; не балансировать один game flow между uplinks без проверки source-IP/session semantics.

**Критерий закрытия:** повторяемые результаты, понятная политика для latency-sensitive flow и зафиксированные лимиты. Отдельно зафиксировать, что VPN/AWG traffic не следует считать NSS-accelerated без специальных доказательств.

## 5. Аппаратный стенд и стабильность

### HW-01 — Подготовить безопасный второй RD03v2 и recovery

**Приоритет:** P0 перед любыми операциями записи во flash.

Нужны:
- визуальное подтверждение RD03v2;
- проверенный образ и SHA-256;
- backup текущей конфигурации;
- проводной доступ;
- локальная процедура возврата/восстановления и независимое питание;
- заранее проверенные условия recovery именно для этой ревизии.

Главный домашний роутер оставить на stock MiWiFi. Ни один текущий CI artifact не прошивать.

**Критерий закрытия:** recovery path проверен и описан до первого экспериментального flash.

### HW-02 — Первичная загрузка и длительный soak

**Приоритет:** P1 после HW-01 и полного CI.

Проверить LAN/DSA, оба радиодиапазона, LuCI/SSH, WAN, DHCP/DNS, firewall, NSS startup, watchdog, reboot/cold boot и повторные потери линка. Провести многочасовой и затем много-дневный soak; собирать RAM trend, dmesg, unexpected reboot, watchdog receipts, UBI/NAND состояние.

**Критерий закрытия:** заранее определённый период без необъяснимых reboot/oops/panic, стабильное восстановление WAN/LAN/Wi-Fi и доказанный доступ к recovery.

## 6. Release / упаковка / публикация

### REL-01 — Реальный подписанный build

**Приоритет:** P1 до публичной установки.

Нужны постоянный signing key под контролем владельца, правильный публичный ключ в образе, реальный HTTPS `packages.adb` URL, согласованные package/kernel versions, hashes, manifests и отсутствие `example.invalid`. Приватный ключ не хранить в Git и не пересылать в чат.

### REL-02 — Пройти release pipeline end-to-end

**Приоритет:** P2 после REL-01.

Проверить `finish-build-v2.sh`, `mkrelease-v2.sh`, `verify-artifacts.py` в режимах release/published/device/packages, package repository indexing/signature, `publish-repo.sh` staging и безопасную публикацию. Сейчас нет доказательства, что этот экспериментальный Dual-WAN baseline оформлен как опубликованный release.

**Критерий закрытия:** локальная сборка release проходит полный verifier, repository доступен и его подписи проверены, install/upgrade/rollback проверены на отдельном RD03v2, release notes содержат реальные NOT TESTED.

## 7. Известные не блокирующие замечания и обслуживание

### MAINT-01 — Kconfig recursive dependency diagnostics

**Приоритет:** P2.

В PREPARE_ONLY остаются три diagnostics для Qt5 GUI, fwknopd/LuCI fwknopd и squeezelite-custom; эти пакеты не выбраны в final `.config`. После изменений feeds/config перепроверить, что это всё ещё unrelated и NSS dependency cycle не вернулся. Не удалять warning без анализа.

### MAINT-02 — Обновления upstream и security review

**Приоритет:** P2, периодически.

Пины зафиксированы: OpenWrt/NSS base, NSS feed, packages/LuCI feeds, QSDK ECM source, kernel 6.18.55. Не делать автоматический массовый bump. Для каждого обновления нужен diff/changelog review, повторное применение всех patches, Kconfig/preflight/full build и аппаратная регрессия затронутых узлов.

### MAINT-03 — Контроль актуальности документации

**Приоритет:** P2.

Ранее были обнаружены stale claims в `DEVELOPMENT_MANUAL_RU.md` и `ecm-policy-routing-port.md`: они говорили, что patch 9002 отсутствует/не применялся, хотя он уже в overlay, прошёл preflight и скомпилировался в CI #124. Эти места обновлены. Поддерживать register и handoff синхронными. Дополнительно перепроверять README: release/install ссылки ведут на upstream ADCDS releases, а не на экспериментальный Dual-WAN branch; это различие должно оставаться явным, чтобы не создавать впечатление, что ветка прошла acceptance.

### MAINT-04 — Решить вопрос branch protection и обязательных CI checks

**Приоритет:** P2; не блокирует работу прошивки напрямую.

На live-проверке GitHub branch API для `work/rd03v2-dualwan-mwan3-baseline` вернул `protected=false`; required status checks отсутствуют. Это может быть допустимо для экспериментальной ветки, но сейчас ничто на стороне GitHub не запрещает продвинуть коммит без обязательного CI gate.

**Действия:** решить, какие защиты нужны для `main` и будущей release-ветки; после стабилизации CI подключить обязательные статические проверки и full-build/verify gate там, где это практически возможно. Не включать жёсткую защиту на экспериментальной ветке до тех пор, пока workflow не станет воспроизводимым и доступным для ручного запуска.

**Критерий закрытия:** принято и документировано решение по branch protection; required checks настроены на защищаемых стабильных ветках либо явно зафиксировано, почему они пока не используются.

## 8. Рекомендуемый порядок работ

1. **CI-04 → CI-01 → CI-02 → CI-03:** получить управляемый manual trigger, затем завершённый CI и final `verify-v2` на актуальном code/test SHA.
2. **HW-01:** только после этого подготовить второй RD03v2 и recovery.
3. **ECM-02 → ECM-03 → ECM-04:** подтвердить реальное ECM/NSS FIB behavior и mark datapath.
4. **DW-01 → DW-02:** сначала firewall/mwan3 и failover без balancing.
5. **DW-03:** принять решение о conntrack handling; не скрывать отсутствие selective cleanup.
6. **DW-05 → DW-06 → DW-04:** IPv4/IPv6, latency/performance, затем реальная потребность в агрегировании одного потока.
7. **HW-02:** soak/reboot/recovery.
8. **REL-01 → REL-02:** только после software/hardware gates — release и публикация.

## 9. Definition of Done

Нельзя объявлять проект готовым только потому, что:
- PREPARE_ONLY прошёл;
- ECM patch применился;
- `ecm.ko` скомпилировался;
- marker notifier есть в module;
- оба image-файла созданы.

Для релиза должны быть отдельно PASS: полный build/verifier, image/package/signature integrity, аппаратный boot/recovery, firewall4/mwan3 runtime, WAN1 и WAN2, failover events, ECM runtime, NSS counters/throughput, latency/loss, stability soak и release repository. Остальное явно остаётся NOT TESTED или NOT IMPLEMENTED.

## Дополнение 2026-12-22 — upstream field evidence и новые проверки

Ниже — результаты сверки с ADCDS RD03v2 v2.1.4. Это входные данные для
плана испытаний нашего форка, а не закрытые задачи и не подтверждение
готовности нашей ветки.

### DW-07 — Подтвердить реальный IPv4 Dual-WAN на втором RD03v2

**Приоритет:** P1, после актуального full CI и hardware recovery gate.

Upstream Issue #60 подтверждает установку mwan3 после добавления
nft-backed iptables dependencies и IPv4 load balancing/failover на двух
симулированных uplinks. Это не заменяет тест двух реальных ISP.

**Действия:**
1. Поднять WAN1 и WAN2 независимо и проверить netifd, адреса, шлюзы, DNS,
   MTU и физические DSA-порты.
2. Проверить failover при tracker `disconnected`, затем отдельно при
   netifd `ifdown` и физическом отключении кабеля.
3. Проверить возврат WAN, повторную регистрацию правил, новую сессию и
   судьбу старой сессии отдельно.
4. Выполнить weighted balancing на множестве независимых потоков и снять
   byte counters каждого WAN.

**Критерий закрытия:** повторяемые тесты обоих реальных каналов с
`mwan3 status`, `ip rule`, route tables, conntrack marks, WAN captures,
ECM/NSS counters, throughput, RTT/jitter/loss. Суммарную скорость не
объявлять по одному TCP-потоку.

### ECM-05 — Сопоставить patch 9002 с upstream v2 limitation

**Приоритет:** P0 для любых заявлений о рабочем NSS Dual-WAN.

Upstream v2.1.4 не содержит v1.14 FIB-rule notifier; upstream VALIDATION
указывает, что issue #36 на v2 не воспроизвели, но полный mwan3 + PPPoE
bench всё ещё нужен. Наш 9002 — отдельная адаптация под pinned QSDK 14.0
и Linux 6.18, а не перенос upstream patch 0030.

**Действия:** сохранить отдельные acceptance cases для rule ADD/DEL,
mwan3 tracker-only `disconnected`, netifd `ifdown`, кабельного failover,
conntrack mark и NSS egress. Сначала свежий full CI/build на точном HEAD,
затем registration/replay/error-unwind/fault injection, lockdep/KASAN и
аппаратный тест на втором RD03v2.

**Критерий закрытия:** полный build/verifier и повторяемый аппаратный
результат с доказательством правильного WAN egress и ECM/NSS counters.
Standalone preflight или наличие notifier marker в старом артефакте
не закрывает задачу.

### NSS-04 — Flow Offloading не должен конфликтовать с NSS

**Приоритет:** P1.

Upstream maintainer в Issue #62 рекомендует держать firewall flow
offloading выключенным при NSS. Пользовательское сообщение 2026-12-21
говорит, что отключение flow offloading устранило reboot loop, но
первопричина не доказана, а точный UCI-переключатель не установлен.

**Действия:** зафиксировать `flow_offloading` и `flow_offloading_hw`
отдельно в базовой конфигурации и тестовом протоколе. Не включать их
автоматически. На изолированном втором устройстве проверять только одну
переменную за запуск, с netconsole и ECM/NSS counters.

**Критерий закрытия:** документированное соответствие каждого UCI option
реальному datapath на этом образе и отсутствие регрессии reboot/throughput
при выбранных значениях. До этого сохранять NSS-safe default.

### WIFI-02 — HE20 2.4 GHz client-dependent regression

**Приоритет:** P2.

Upstream Issue #63 содержит замеры падения AP TX rate до 6 Mbit/s в HE20.
Эффект зависел от клиента: Intel AX201 заметно выигрывал от HT20, а
Samsung S24 в follow-up сохранял более высокую среднюю скорость в HE20
несмотря на rate drops.

**Критерий закрытия:** тест HE20/HT20 минимум на AX201 и современном
телефоне, отдельно downlink/uplink, station bitrate/retries/failures,
iperf3 LAN-only и latency under load. Не форсировать HT20 глобально на
основании одного клиента.

### SVC-01 — dnsmasq UDP receive regression report

**Приоритет:** P2, только вторичный стенд.

Upstream Issue #64 описывает drops DNS/DHCP UDP sockets на v2.1.4 /
Linux 6.18.55, но reporter использовал нестандартные socket buffer и
dnsmasq параметры, а первопричина не подтверждена.

**Критерий закрытия:** контролируемое воспроизведение на штатной
конфигурации с сохранёнными версиями dnsmasq/kernel, `/proc/net/udp`,
`/proc/net/snmp`, RAM и logread. Не добавлять автоматический dnsmasq
restart без диагностического критерия и подтверждённого теста.

### WIFI-03 — Q6 / QCN6122 multi-day soak

**Приоритет:** P2, перед release.

Upstream Issue #65 описывает один Q6 assert после около 9.5 суток
работы; kernel восстановил радио примерно за 3 секунды, сам router
не перезагрузился.

**Критерий закрытия:** длительный soak с NSS Wi-Fi offload, сохранением
remoteproc/Q6 logs, watchdog receipts, uptime и клиентскими probe/ping.
Один успешно восстановленный assert не следует трактовать ни как
доказательство стабильности, ни как массовый дефект.

Источники и подробная градация доказательств:
[UPSTREAM_RD03V2_EVIDENCE_RU.md](UPSTREAM_RD03V2_EVIDENCE_RU.md),
[ADCDS Issue #60](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/60),
[#62](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/62),
[#63](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/63),
[#64](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/64),
[#65](https://github.com/ADCDS/openwrt-xiaomi-ax3000t-rd03v2/issues/65).

---

**Правило обновления реестра:** при каждом закрытии задачи указать дату, code/test SHA, CI run ID или hardware test ID, evidence/log path и конкретный результат. Не закрывать задачу на основании предположения или соседнего, но не того SHA.
