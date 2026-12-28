#pragma once

#if defined(_WIN32)
#include <windows.h>
#else
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
#include <cstddef>
#include <fstream>
#include <string>

namespace e2lsh::os {

// Mapped input pages contribute to the process working set as they are read.
class MappedFile {
 public:
  MappedFile() = default;
  MappedFile(const MappedFile&) = delete;
  MappedFile& operator=(const MappedFile&) = delete;
  ~MappedFile() {
#if defined(_WIN32)
    if (view_) UnmapViewOfFile(view_);
#else
    if (view_) munmap(const_cast<void*>(view_), size_);
#endif
  }

  bool openRead(const std::string& path) {
    if (view_) return false;
#if defined(_WIN32)
    HANDLE file = CreateFileA(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr,
                              OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) return false;
    LARGE_INTEGER bytes;
    if (GetFileSizeEx(file, &bytes) && bytes.QuadPart > 0) {
      size_ = static_cast<std::size_t>(bytes.QuadPart);
      HANDLE mapping = CreateFileMappingW(file, nullptr, PAGE_READONLY, 0, 0, nullptr);
      if (mapping) {
        view_ = MapViewOfFile(mapping, FILE_MAP_READ, 0, 0, 0);
        CloseHandle(mapping);
      }
    }
    CloseHandle(file);
#else
    const int fd = open(path.c_str(), O_RDONLY);
    if (fd < 0) return false;
    struct stat info;
    if (!fstat(fd, &info) && info.st_size > 0) {
      size_ = static_cast<std::size_t>(info.st_size);
      void* p = mmap(nullptr, size_, PROT_READ, MAP_SHARED, fd, 0);
      if (p != MAP_FAILED) view_ = p;
    }
    close(fd);
#endif
    return view_ != nullptr;
  }

  const void* data() const { return view_; }
  std::size_t size() const { return size_; }

 private:
  const void* view_ = nullptr;
  std::size_t size_ = 0;
};

// Peak resident set of this process in MiB. It counts mapped input pages, like
// the Windows peak working set. Returns 0 where the runner measures it instead.
inline double peak_mib() {
#if defined(__linux__)
  std::ifstream status("/proc/self/status");
  for (std::string key; status >> key; status.ignore(4096, '\n')) {
    double kib;
    if (key == "VmHWM:" && status >> kib) return kib / 1024;
  }
#endif
  return 0;
}
}  // namespace e2lsh::os
