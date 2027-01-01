#include <Uefi.h>
#include <Guid/Fdt.h>
#include <Library/BaseMemoryLib.h>
#include <Library/FdtLib.h>
#include <Library/UefiLib.h>
#include <Library/UefiBootServicesTableLib.h>
#include <Library/MemoryAllocationLib.h>

EFI_STATUS
EFIAPI
UefiMain (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE  *SystemTable
  )
{
  EFI_STATUS             Status;
  EFI_CONFIGURATION_TABLE  *ConfigEntry;
  VOID                     *Fdt;
  UINTN                    Index;
  UINTN                    FdtCount;
  EFI_MEMORY_DESCRIPTOR  *MemoryMap;
  UINTN                  MemoryMapSize;
  UINTN                  MapKey;
  UINTN                  DescriptorSize;
  UINT32                 DescriptorVersion;
  UINTN                  DescriptorCount;

  (VOID)ImageHandle;
  MemoryMap = NULL;
  Fdt = NULL;
  FdtCount = 0;
  ConfigEntry = SystemTable->ConfigurationTable;
  if ((SystemTable->NumberOfTableEntries != 0) && (ConfigEntry == NULL)) {
    Print (L"BOOTPROBE:TABLES:INVALID\n");
    return EFI_COMPROMISED_DATA;
  }

  for (Index = 0; Index < SystemTable->NumberOfTableEntries; ++Index) {
    if (CompareGuid (&ConfigEntry[Index].VendorGuid, &gFdtTableGuid)) {
      Fdt = ConfigEntry[Index].VendorTable;
      ++FdtCount;
    }
  }

  if (FdtCount == 0) {
    Print (L"BOOTPROBE:FDT:ABSENT\n");
  } else if ((FdtCount != 1) || (Fdt == NULL) || (FdtCheckHeader (Fdt) != 0)) {
    Print (L"BOOTPROBE:FDT:INVALID count=%lu\n", (UINT64)FdtCount);
    return EFI_COMPROMISED_DATA;
  } else {
    Print (
      L"BOOTPROBE:FDT:OK total=%u version=%u\n",
      FdtTotalSize (Fdt),
      FdtVersion (Fdt)
      );
  }

  MemoryMap = NULL;
  MemoryMapSize = 0;
  MapKey = 0;
  DescriptorSize = 0;
  DescriptorVersion = 0;
  DescriptorCount = 0;

  Print(L"BOOTPROBE:START\n");
  Status = gBS->GetMemoryMap(
                  &MemoryMapSize,
                  MemoryMap,
                  &MapKey,
                  &DescriptorSize,
                  &DescriptorVersion
                  );
  if (Status != EFI_BUFFER_TOO_SMALL || DescriptorSize == 0) {
    Print(L"BOOTPROBE:MEMMAP:FAIL status=%r\n", Status);
    return EFI_ABORTED;
  }

  MemoryMapSize += 2 * DescriptorSize;
  MemoryMap = AllocatePool(MemoryMapSize);
  if (MemoryMap == NULL) {
    Print(L"BOOTPROBE:ALLOC:FAIL\n");
    return EFI_OUT_OF_RESOURCES;
  }

  Status = gBS->GetMemoryMap(
                  &MemoryMapSize,
                  MemoryMap,
                  &MapKey,
                  &DescriptorSize,
                  &DescriptorVersion
                  );
  if (EFI_ERROR(Status) || DescriptorSize < sizeof(EFI_MEMORY_DESCRIPTOR)) {
    Print(L"BOOTPROBE:MEMMAP:FAIL status=%r\n", Status);
    FreePool(MemoryMap);
    return EFI_ABORTED;
  }

  DescriptorCount = MemoryMapSize / DescriptorSize;
  Print(L"BOOTPROBE:MEMMAP:OK descriptors=%lu version=%u\n", (UINT64)DescriptorCount, DescriptorVersion);
  FreePool(MemoryMap);
  Print(L"BOOTPROBE:RETURN:SUCCESS\n");
  return EFI_SUCCESS;
}
