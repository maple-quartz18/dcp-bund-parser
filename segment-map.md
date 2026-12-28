| Component | Segment | Mach-O fileoff + size | BUND range | Table entry |
|---|---|---|---|---|
| kernel | __TEXT | 0x1000 + 0x11000 | [0x0, 0x11000) | ktxt @ 0x270 |
| kernel | __DATA | 0x12000 + 0x2000 | [0x804000, 0x806000) | kdat @ 0x2b8 |
| kernel | __IMAGE_END | 0x14000 + 0x0 | — | No file bytes |
| roottask | __TEXT | 0x0 + 0x22000 | [0x11000, 0x33000) | rtxt @ 0x288 |
| roottask | __DATA | 0x22000 + 0x1000 | [0x80c000, 0x80d000) | rdat @ 0x2d0 |
| roottask | __DATA_CONST | 0x24000 + 0x0 | — | No file bytes |
| roottask | __LINKEDIT | 0x24000 + 0x0 | — | No file bytes |
| dcp_legacy | __TEXT | 0x1000 + 0x773000 | [0x33000, 0x7a6000) | utxt @ 0x2a0 |
| dcp_legacy | __DATA | 0x774000 + 0x62c000 | [0x810000, 0xe3c000) | udat @ 0x2e8 |
| dcp_legacy | __OS_LOG | 0xda0000 + 0x24000 | [0x1054000, 0x1078000) | oslg @ 0x360 |
| dcp_legacy | __DATA_CONST | 0xdc4000 + 0x43000 | [0xfc4000, 0x1007000) | udat @ 0x2e8 |
| dcp_legacy | __DATA_SHARED_RW | 0xe07000 + 0x6000 | [0x101c000, 0x1022000) | dsrw @ 0x318 |
| dcp_legacy | APPCONFIG | 0xe0f000 + 0x3000 | [0x1010000, 0x1013000) | udat @ 0x2e8 |
| dcp_legacy | METADATA | 0xe12000 + 0x1000 | [0x1018000, 0x1019000) | udat @ 0x2e8 |
| dcp_trusted | __TEXT | 0x1000 + 0x5e000 | [0x7a6000, 0x804000) | utxt @ 0x2a0 |
| dcp_trusted | __DATA | 0x5f000 + 0x11b000 | [0xe97000, 0xfb2000) | udat @ 0x2e8 |
| dcp_trusted | __OS_LOG | 0x17a000 + 0x2000 | [0x1078000, 0x107a000) | oslg @ 0x360 |
| dcp_trusted | __DATA_CONST | 0x17c000 + 0x8000 | [0x1007000, 0x100f000) | udat @ 0x2e8 |
| dcp_trusted | APPCONFIG | 0x184000 + 0x3000 | [0x1013000, 0x1016000) | udat @ 0x2e8 |
| dcp_trusted | METADATA | 0x187000 + 0x1000 | [0x1019000, 0x101a000) | udat @ 0x2e8 |

OS log order verified on this sample using each Mach-O __string section size, its final null byte, and zero padding through the segment boundary. The reverse order leaves nonzero data in the proposed first segment padding.
