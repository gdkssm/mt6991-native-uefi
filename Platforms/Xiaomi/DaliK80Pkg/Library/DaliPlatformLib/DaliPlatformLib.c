#include <Uefi.h>
#include <Library/BaseLib.h>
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
  INT32       Root;
  INT32       CompatibleLength;
  CONST CHAR8 *Compatible;
  UINTN       Offset;
  UINTN       EntryLength;

  if ((Fdt == NULL) || (PlatformId == NULL)) {
    return EFI_INVALID_PARAMETER;
  }

  *PlatformId = DALI_PLATFORM_ID_UNKNOWN;
  if (FdtCheckHeader (Fdt) != 0) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformLib: invalid FDT\n"));
    return EFI_COMPROMISED_DATA;
  }

  Root = 0;

  Compatible = FdtGetProp (Fdt, Root, "compatible", &CompatibleLength);
  if ((Compatible == NULL) || (CompatibleLength <= 0)) {
    return EFI_COMPROMISED_DATA;
  }

  for (Offset = 0; Offset < (UINTN)CompatibleLength; Offset += EntryLength + 1) {
    EntryLength = AsciiStrnLenS (&Compatible[Offset], (UINTN)CompatibleLength - Offset);
    if ((Offset + EntryLength) >= (UINTN)CompatibleLength) {
      return EFI_COMPROMISED_DATA;
    }

    if (AsciiStrCmp (&Compatible[Offset], "mediatek,MT6991") == 0) {
      *PlatformId = DALI_PLATFORM_ID_MT6991;
      return EFI_SUCCESS;
    }
  }

  DEBUG ((DEBUG_ERROR, "DaliPlatformLib: unsupported root compatible\n"));
  return EFI_UNSUPPORTED;
}
