# syscon

QEMU `sifive,test0` / `syscon-poweroff` / `syscon-reboot` finisher and scratchpad controller.

## Registers

| Offset | Name | Description |
| :---: | :---: | :---: |
| 0x00 | `finisher` | Write `0x5555` pass/poweroff, `0x7777` reboot, `0x3333\|(code<<16)` fail |
| 0x04 | `rst_cause` | Latched reset/exit cause |
| 0x10..0x1C | `scratch0..3` | General-purpose 32-bit scratchpad registers |

