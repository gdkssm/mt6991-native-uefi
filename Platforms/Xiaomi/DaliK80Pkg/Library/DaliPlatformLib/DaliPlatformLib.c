#include <Uefi.h>
#include <Library/DebugLib.h>
#include <Library/FdtLib.h>
#include <Library/DaliPlatformLib.h>

EFI_STATUS
EFIAPI
DaliGetPlatformId (
  IN  CONST VOID  *Fdt,
  OUT UINT32      *PlatformId
  )
{
  INT32  Root;

  if ((Fdt == NULL) || (PlatformId == NULL)) {
    return EFI_INVALID_PARAMETER;
  }

  *PlatformId = DALI_PLATFORM_ID_UNKNOWN;
  if (FdtCheckHeader (Fdt) != 0) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformLib: invalid FDT\n"));
    return EFI_COMPROMISED_DATA;
  }

  Root = 0;

  if (FdtNodeCheckCompatible (Fdt, Root, "xiaomi,dali") == 0) {
    if ((FdtNodeCheckCompatible (Fdt, Root, "mediatek,mt6991") != 0) &&
        (FdtNodeCheckCompatible (Fdt, Root, "mediatek,MT6991") != 0))
    {
      DEBUG ((DEBUG_ERROR, "DaliPlatformLib: Dali FDT lacks MT6991 compatible\n"));
      return EFI_UNSUPPORTED;
    }

    *PlatformId = DALI_PLATFORM_ID_DALI;
    return EFI_SUCCESS;
  }

  DEBUG ((DEBUG_ERROR, "DaliPlatformLib: unsupported root compatible\n"));
  return EFI_UNSUPPORTED;
}
