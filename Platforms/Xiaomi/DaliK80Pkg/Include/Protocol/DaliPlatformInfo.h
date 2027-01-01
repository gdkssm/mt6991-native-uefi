#ifndef DALI_PLATFORM_INFO_PROTOCOL_H_
#define DALI_PLATFORM_INFO_PROTOCOL_H_

#include <Uefi.h>

#define DALI_PLATFORM_INFO_PROTOCOL_REVISION  0x00010000
#define DALI_PLATFORM_INFO_PROTOCOL_GUID \
  { 0x7f1b8e62, 0x2e9a, 0x4c83, { 0x9b, 0x41, 0x70, 0x8d, 0x36, 0xa2, 0xf1, 0x05 } }

extern EFI_GUID gDaliPlatformInfoProtocolGuid;

typedef struct {
  UINT32  Revision;
  UINT32  PlatformId;
} DALI_PLATFORM_INFO_PROTOCOL;

#endif
