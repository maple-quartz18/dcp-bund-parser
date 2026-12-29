# M6 Mac mini coprocessor observations

Collected on a J873g / T8152 Mac mini running macOS 27.2.1 (26B131), using the IODeviceTree and IOService planes. IOService showed 16 RTBuddy roles and a separate SEP service.

| IOService role | IODeviceTree node under arm-io | Compatible |
| --- | --- | --- |
| GFX / GFX1 | gfx-asc@82600000 / gfx1-asc@82E00000 | iop,ascwrap-v8 |
| ANE / ANE1 | ane@19600000 / ane1@81600000 | iop-ane,ascwrap-v8 |
| DCP / DCPEXT0 / DCPEXT1 | dcp@86E00000 / dcpext0@2AE00000 / dcpext1@2E00000 | iop,ascwrap-v8 |
| AOP / AOP2 | aop@10600000 / aop2@11600000 | iop,ascwrap-v8 |
| PMP / SIO | pmp@E00000 / sio@31E00000 | iop,ascwrap-v8 |
| ANS2 / SMC | ans@21600000 / smc@C600000 | iop,ascwrap-v8 |
| ACIO0 / ACIO1 / ACIO3 | acio0@1F00000 / acio1@9F00000 / acio3@11F00000 | acio,v2 |
| SEP | sep@8A600000 | iop-sep,ascwrap-v8 |

Each listed node exposes a `reg` property. The GFX pair has distinct interrupt descriptors and power-gate IDs 0x51 and 0x52. The DCP instances have distinct interrupt descriptors and power-gate IDs 0x26, 0x2c and 0x2d. The addresses in the table are the device-tree node unit addresses.

Runtime RTKit versions included `armv8_lightning_Oz_flto_pac-3514.41.1.release` for GFX/GFX1, `armv8_chinook_Oz_flto_pac-3514.41.1.release` for ANE/ANE1/SIO, and the Chinook build without the `pac` label for PMP. The AOP/AOP2 Preboot files contained `armv8_cl4_Oz_flto_pac-3514.41.1.release`. The latter is a disk observation. All three DCP nodes reported the same UUID, matching the `dcp_legacy` Mach-O identity in the parsed BUND.

The device tree describes controller instances and their resources. Physical core counts and controller ISA features remain unverified. The `ascwrap-v8` compatible name describes the exposed interface, and the RTKit strings are firmware build labels.

To reproduce the system inventory on macOS:

```sh
ioreg -p IODeviceTree -l -w0
ioreg -r -c RTBuddy -d 1 -l -w0
```
