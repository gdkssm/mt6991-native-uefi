#include <Uefi.h>
#include <Library/DebugLib.h>
#include <Library/DaliPlatformLib.h>
#include <Library/UefiDriverEntryPoint.h>

EFI_STATUS
EFIAPI
DaliPlatformDxeEntryPoint (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE  *SystemTable
  )
{
  EFI_STATUS  Status;
  UINT32      PlatformId;

  Status = DaliGetPlatformId (&PlatformId);
  if (EFI_ERROR (Status)) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformDxe: platform detection failed: %r\n", Status));
    return Status;
  }

  DEBUG ((DEBUG_INFO, "DaliPlatformDxe: MT6991 platform identified (id=%u)\n", PlatformId));
  return EFI_SUCCESS;
}
