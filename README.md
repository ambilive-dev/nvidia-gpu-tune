# nvidia-gpu-tune

Persistent NVIDIA GPU tuning: memory offset **+1200 MHz** and a **475 W** power limit,
applied at every boot by a small script and a systemd unit.

A tiny script plus a systemd service that apply two NVIDIA GPU parameters through NVML
on every system boot:

- **memory offset +1200 MHz** (NVML `MemClkVfOffset` = 2400; on an RTX 5090 that is a
  maximum memory clock of 15201 MHz / 30.4 Gbit/s, holding 15001 MHz under load);
- **power limit 475 W** (stock is 600 W).

Why: in token generation the bottleneck is reading weights and cache from memory, not
arithmetic. On an RTX 5090 test bench the combination “475 W limit + memory +1200 MHz”
gave the best balance of speed and stability in local-model benchmarks (Basalt 0.8.0,
Qwen4-35B-A3B): up to 598 tokens/s on dialogue, TTFT 0.14 s.

## Files

- `nvidia-gpu-tune.py` — the script: python3 + ctypes, library `libnvidia-ml.so.1`;
- `nvidia-power-limit.service` — systemd `oneshot` service, `RemainAfterExit=yes`;
- `99-nvidia-gpu-tune` — systemd-sleep hook, re-applies the tuning after resume.

## Installation

A convenience installer does the same steps (requires sudo):

```bash
sudo ./install.sh
```

Or manually:

```bash
sudo cp nvidia-gpu-tune.py /usr/local/sbin/
sudo chmod +x /usr/local/sbin/nvidia-gpu-tune.py
sudo cp nvidia-power-limit.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nvidia-power-limit.service

# optional but recommended: survive suspend/resume
sudo cp 99-nvidia-gpu-tune /usr/lib/systemd/system-sleep/
sudo chmod 0755 /usr/lib/systemd/system-sleep/99-nvidia-gpu-tune
sudo touch /var/log/nvidia-gpu-tune-resume.log
```

## Sleep and resume

Suspend powers the GPU down, and resume re-initialises it: the power limit drops back
to stock while the memory offset may survive. A boot-time service never runs again, so
the limit would silently stay at 600 W. The `99-nvidia-gpu-tune` hook is called by
systemd-sleep with `post` after resume and runs the same script again; the result goes
to `/var/log/nvidia-gpu-tune-resume.log`.

## Verification

```bash
systemctl status nvidia-power-limit.service
nvidia-smi --query-gpu=power.limit,clocks.mem.max --format=csv
```

Expected: the service is `active (exited)`, `power.limit` is 475 W, and the maximum
memory clock is 15201 MHz.

## How it works

The script waits up to 60 seconds for NVML to answer (the GPU may not be ready at boot),
sets the memory offset and the power limit, then **reads the offset back** and confirms
it was applied. If it was not applied, it exits with a non-zero code and the service
shows that in the journal.

## Requirements

- proprietary NVIDIA driver with NVML support (tested on 620.73.04);
- python3 (standard library only).

## Disclaimer

Memory overclocking and changing the power limit affect stability and warranty. The
values are tuned for a specific RTX 5090 instance with a specific cooling solution; on
another card the profile may behave differently. Check it on your own tasks and repeat
the measurements: a single generation-speed run is noisy, and it is more reliable to
look at several runs and at the stable prefill.

## License

MIT.

---

# nvidia-gpu-tune (русский)

Персистентный тюнинг NVIDIA GPU: смещение памяти **+1200 МГц** и лимит мощности
**475 Вт**, применяемые при каждой загрузке небольшим скриптом и службой systemd.

Небольшой скрипт и служба systemd, которые при каждой загрузке системы применяют два
параметра видеокарты NVIDIA через NVML:

- **смещение памяти +1200 МГц** (NVML `MemClkVfOffset` = 2400; на RTX 5090 это
  максимальная частота памяти 15201 МГц / 30,4 Гбит/с, под нагрузкой держится
  15001 МГц);
- **лимит мощности 475 Вт** (сток — 600 Вт).

Зачем: в генерации токенов узкое место — чтение весов и кэша из памяти, а не
арифметика. На стенде с RTX 5090 связка «лимит 475 Вт + память +1200 МГц» дала
лучший баланс скорости и стабильности в бенчмарках локальной модели (Basalt 0.8.0,
Qwen4-35B-A3B): до 598 токенов в секунду на диалоге, TTFT 0,14 с.

## Файлы

- `nvidia-gpu-tune.py` — скрипт: python3 + ctypes, библиотека `libnvidia-ml.so.1`;
- `nvidia-power-limit.service` — служба systemd `oneshot`, `RemainAfterExit=yes`;
- `99-nvidia-gpu-tune` — хук systemd-sleep, повторяет тюнинг после резюма.

## Установка

Удобный инсталлятор выполняет те же шаги (нужен sudo):

```bash
sudo ./install.sh
```

Или вручную:

```bash
sudo cp nvidia-gpu-tune.py /usr/local/sbin/
sudo chmod +x /usr/local/sbin/nvidia-gpu-tune.py
sudo cp nvidia-power-limit.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nvidia-power-limit.service

# по желанию, но настоятельно: переживать сон и резюм
sudo cp 99-nvidia-gpu-tune /usr/lib/systemd/system-sleep/
sudo chmod 0755 /usr/lib/systemd/system-sleep/99-nvidia-gpu-tune
sudo touch /var/log/nvidia-gpu-tune-resume.log
```

## Сон и резюм

Сон обесточивает видеокарту, а резюм инициализирует её заново: лимит мощности
откатывается к стоку, смещение памяти при этом может выжить. Служба, привязанная к
загрузке, больше не запускается, и лимит молча остаётся на 600 Вт. Хук
`99-nvidia-gpu-tune` вызывается systemd-sleep с аргументом `post` после резюма и
запускает тот же скрипт ещё раз; результат пишется в
`/var/log/nvidia-gpu-tune-resume.log`.

## Проверка

```bash
systemctl status nvidia-power-limit.service
nvidia-smi --query-gpu=power.limit,clocks.mem.max --format=csv
```

Ожидаемо: служба `active (exited)`, `power.limit` 475 Вт, максимальная частота
памяти 15201 МГц.

## Как это работает

Скрипт ждёт до 60 секунд, пока NVML ответит (на старте системы GPU может быть ещё
не готов), выставляет смещение памяти и лимит мощности, затем **считывает смещение
обратно** и подтверждает, что оно применилось. Если не применилось — завершается с
ненулевым кодом, и служба это покажет в журнале.

## Требования

- проприетарный драйвер NVIDIA с поддержкой NVML (проверено на 620.73.04);
- python3 (только стандартная библиотека).

## Дисклеймер

Разгон памяти и смена лимита мощности влияют на стабильность и гарантию. Значения
подобраны под конкретный экземпляр RTX 5090 с конкретным охлаждением; на другой
карте профиль может вести себя иначе. Проверяйте на своих задачах и повторяйте
замеры: одиночный прогон скорости генерации шумит, надёжнее смотреть несколько
прогонов и стабильный prefill.

## Лицензия

MIT.

---

# nvidia-gpu-tune (español)

Ajuste persistente de la GPU NVIDIA: desplazamiento de memoria **+1200 MHz** y un
límite de potencia de **475 W**, aplicados en cada arranque por un pequeño script y
una unidad systemd.

Un script pequeño y un servicio systemd que aplican en cada arranque del sistema dos
parámetros de la GPU NVIDIA mediante NVML:

- **desplazamiento de memoria +1200 MHz** (NVML `MemClkVfOffset` = 2400; en una RTX
  5090 eso es una frecuencia máxima de memoria de 15201 MHz / 30,4 Gbit/s, que bajo
  carga se mantiene en 15001 MHz);
- **límite de potencia 475 W** (de serie es 600 W).

Por qué: en la generación de tokens el cuello de botella es leer pesos y caché de la
memoria, no la aritmética. En un banco de pruebas con RTX 5090, la combinación
«límite 475 W + memoria +1200 MHz» dio el mejor equilibrio de velocidad y estabilidad
en las pruebas de un modelo local (Basalt 0.8.0, Qwen4-35B-A3B): hasta 598 tokens/s en
diálogo, TTFT 0,14 s.

## Archivos

- `nvidia-gpu-tune.py` — el script: python3 + ctypes, biblioteca `libnvidia-ml.so.1`;
- `nvidia-power-limit.service` — servicio systemd `oneshot`, `RemainAfterExit=yes`;
- `99-nvidia-gpu-tune` — hook de systemd-sleep, reaplica el ajuste tras reanudar.

## Instalación

Un instalador cómodo realiza los mismos pasos (requiere sudo):

```bash
sudo ./install.sh
```

O manualmente:

```bash
sudo cp nvidia-gpu-tune.py /usr/local/sbin/
sudo chmod +x /usr/local/sbin/nvidia-gpu-tune.py
sudo cp nvidia-power-limit.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nvidia-power-limit.service

# opcional pero recomendado: sobrevivir a la suspensión y reanudación
sudo cp 99-nvidia-gpu-tune /usr/lib/systemd/system-sleep/
sudo chmod 0755 /usr/lib/systemd/system-sleep/99-nvidia-gpu-tune
sudo touch /var/log/nvidia-gpu-tune-resume.log
```

## Suspensión y reanudación

La suspensión apaga la GPU y la reanudación la reinicializa: el límite de potencia vuelve
al valor de serie, mientras que el desplazamiento de memoria puede sobrevivir. El servicio
de arranque no se ejecuta de nuevo y el límite se queda silenciosamente en 600 W. El hook
`99-nvidia-gpu-tune` lo llama systemd-sleep con el argumento `post` tras reanudar y ejecuta
el mismo script otra vez; el resultado va a `/var/log/nvidia-gpu-tune-resume.log`.

## Verificación

```bash
systemctl status nvidia-power-limit.service
nvidia-smi --query-gpu=power.limit,clocks.mem.max --format=csv
```

Esperado: el servicio está `active (exited)`, `power.limit` es 475 W y la frecuencia
máxima de memoria es 15201 MHz.

## Cómo funciona

El script espera hasta 60 segundos a que NVML responda (la GPU puede no estar lista al
arrancar), ajusta el desplazamiento de memoria y el límite de potencia, luego **vuelve
a leer el desplazamiento** y confirma que se aplicó. Si no se aplicó, termina con un
código distinto de cero y el servicio lo muestra en el journal.

## Requisitos

- controlador privativo de NVIDIA con soporte NVML (probado en 620.73.04);
- python3 (solo biblioteca estándar).

## Aviso

El overclock de memoria y el cambio del límite de potencia afectan a la estabilidad y
a la garantía. Los valores están ajustados para una instancia concreta de RTX 5090 con
una refrigeración concreta; en otra tarjeta el perfil puede comportarse de otra forma.
Compruébelo en sus propias tareas y repita las mediciones: una sola ejecución de
velocidad de generación es ruidosa, y es más fiable mirar varias ejecuciones y el
prefill estable.

## Licencia

MIT.
