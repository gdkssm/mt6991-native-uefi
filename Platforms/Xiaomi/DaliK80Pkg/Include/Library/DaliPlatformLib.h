#ifndef DALI_PLATFORM_LIB_H_
#define DALI_PLATFORM_LIB_H_

#include <Uefi.h>

#define DALI_PLATFORM_ID_UNKNOWN  0
#define DALI_PLATFORM_ID_MT6991  1

EFI_STATUS
EFIAPI
DaliGetPlatformId (
  IN  CONST VOID  *Fdt,
  OUT UINT32      *PlatformId
  );

#endif
