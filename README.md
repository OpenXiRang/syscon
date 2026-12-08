# syscon

System controller, test finisher, and optional QEMU `pvpanic-mmio` event reporter IP (`RegIf` APB4 slave).

## Features

- Baseline (`pvpanic: false`): SiFive `test` / `syscon` finisher (`0x5555` poweroff, `0x7777` reboot, `0x3333 | (code<<16)` fail), `rst_cause`, and 4x 32-bit `scratch` registers.
- Optional QEMU/Cloud-Hypervisor `pvpanic-mmio` (`pvpanic: true`): `pvpanic_cap` (`0x20` = `3`), `pvpanic_evt` (`0x24` W), `pvpanic_sts` (`0x28` R), and `panicked` output signal.
