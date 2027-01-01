#include <Uefi.h>
#include <Library/DebugLib.h>
#include <Library/FdtLib.h>
#include <Library/HobLib.h>
#include <Pi/PiHob.h>
#include <Guid/FdtHob.h>
#include <Library/DaliPlatformLib.h>

EFI_STATUS
EFIAPI
DaliGetPlatformId (
  OUT UINT32  *PlatformId
  )
{
  CONST VOID          *Fdt;
  INT32               Root;
  EFI_HOB_GUID_TYPE   *FdtHob;

  if (PlatformId == NULL) {
    return EFI_INVALID_PARAMETER;
  }

  *PlatformId = DALI_PLATFORM_ID_UNKNOWN;
  FdtHob = GetFirstGuidHob (&gFdtHobGuid);
  if (FdtHob == NULL) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformLib: FDT HOB missing\n"));
    return EFI_NOT_FOUND;
  }

  if (GET_GUID_HOB_DATA_SIZE (FdtHob) != sizeof (UINTN)) {
    return EFI_COMPROMISED_DATA;
  }

  Fdt = (CONST VOID *)(UINTN)(*(UINTN *)GET_GUID_HOB_DATA (FdtHob));
  if (Fdt == NULL) {
    return EFI_NOT_FOUND;
  }
  if (FdtCheckHeader (Fdt) != 0) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformLib: invalid FDT\n"));
    return EFI_COMPROMISED_DATA;
  }

  Root = 0;

  if (FdtNodeCheckCompatible (Fdt, Root, "mediatek,MT6991") == 0) {
    *PlatformId = DALI_PLATFORM_ID_MT6991;
    return EFI_SUCCESS;
  }

  DEBUG ((DEBUG_ERROR, "DaliPlatformLib: unsupported root compatible\n"));
  return EFI_UNSUPPORTED;
}
