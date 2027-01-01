#include <Uefi.h>
#include <Library/BaseMemoryLib.h>
#include <Library/DebugLib.h>
#include <Library/DaliPlatformLib.h>
#include <Library/UefiBootServicesTableLib.h>
#include <Library/UefiDriverEntryPoint.h>
#include <Guid/Fdt.h>
#include <Protocol/DaliPlatformInfo.h>

STATIC DALI_PLATFORM_INFO_PROTOCOL  mDaliPlatformInfo;

EFI_STATUS
EFIAPI
DaliPlatformDxeEntryPoint (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE  *SystemTable
  )
{
  EFI_STATUS             Status;
  EFI_CONFIGURATION_TABLE *ConfigTable;
  CONST VOID             *Fdt;
  UINTN                   Index;
  UINT32                  PlatformId;

  if (SystemTable == NULL) {
    return EFI_INVALID_PARAMETER;
  }

  Fdt         = NULL;
  ConfigTable = SystemTable->ConfigurationTable;
  if ((SystemTable->NumberOfTableEntries != 0) && (ConfigTable == NULL)) {
    return EFI_COMPROMISED_DATA;
  }
  for (Index = 0; Index < SystemTable->NumberOfTableEntries; Index++) {
    if (CompareGuid (&ConfigTable[Index].VendorGuid, &gFdtTableGuid)) {
      Fdt = ConfigTable[Index].VendorTable;
      break;
    }
  }

  if (Fdt == NULL) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformDxe: FDT configuration table missing\n"));
    return EFI_NOT_FOUND;
  }

  Status = DaliGetPlatformId (Fdt, &PlatformId);
  if (EFI_ERROR (Status)) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformDxe: platform detection failed: %r\n", Status));
    return Status;
  }

  mDaliPlatformInfo.Revision   = DALI_PLATFORM_INFO_PROTOCOL_REVISION;
  mDaliPlatformInfo.PlatformId = PlatformId;
  Status = gBS->InstallProtocolInterface (
                  &ImageHandle,
                  &gDaliPlatformInfoProtocolGuid,
                  EFI_NATIVE_INTERFACE,
                  &mDaliPlatformInfo
                  );
  if (EFI_ERROR (Status)) {
    DEBUG ((DEBUG_ERROR, "DaliPlatformDxe: protocol install failed: %r\n", Status));
    return Status;
  }

  DEBUG ((DEBUG_INFO, "DaliPlatformDxe: MT6991 SoC identified (id=%u)\n", PlatformId));
  return EFI_SUCCESS;
}
