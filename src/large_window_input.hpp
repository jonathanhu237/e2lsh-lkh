#pragma once
// Benchmark reader. On Windows, mapping one large file at once can make the OS
// charge already-consumed input to the working set. Keep a bounded ring of
// views instead, with random access for QT's historical representatives.
#include "quadtree_compare.hpp"
#include <cstdint>
#include <memory>

class LargeB {
#if defined(_WIN32)
  struct Close {
    void operator()(void* p) const {
      if (p && p != INVALID_HANDLE_VALUE) CloseHandle(p);
    }
  };
  using Handle = std::unique_ptr<void, Close>;
  Handle file_, map_;
#else
  int fd_ = -1;
#endif
  struct View {
    const unsigned char* data = nullptr;
    size_t block = SIZE_MAX, length = 0;
    View() = default;
    View(const View&) = delete;
    View& operator=(const View&) = delete;
    void reset() {
#if defined(_WIN32)
      if (data) UnmapViewOfFile(data);
#else
      if (data) munmap(const_cast<unsigned char*>(data), length);
#endif
      data = nullptr;
      block = SIZE_MAX;
    }
    ~View() { reset(); }
  };
  static constexpr size_t bytes = 1 << 17, slots = 1024;
  std::vector<View> views_;
  std::vector<int> table_;
  size_t next_ = 0, size_ = 0, latest_id_ = SIZE_MAX;
  const double* latest_ = nullptr;

  const float* row(size_t id) {
    if (id >= n) throw std::out_of_range("B source row");
    const size_t off = 16 + id * d * sizeof(float), b = off / bytes;
    int& k = table_[b];
    if (k < 0) {
      k = static_cast<int>(next_++ % slots);
      View& v = views_[k];
      if (v.data) table_[v.block] = -1;
      v.reset();
      const size_t start = b * bytes;
      // A row can cross a block boundary.
      const size_t length = std::min(bytes + d * sizeof(float), size_ - start);
#if defined(_WIN32)
      v.data = static_cast<const unsigned char*>(
          MapViewOfFile(map_.get(), FILE_MAP_READ, DWORD(start >> 32), DWORD(start), length));
#else
      void* p = mmap(nullptr, length, PROT_READ, MAP_SHARED, fd_, off_t(start));
      v.data = p == MAP_FAILED ? nullptr : static_cast<const unsigned char*>(p);
#endif
      v.length = length;
      if (!v.data) throw std::runtime_error("B view mapping failed");
      v.block = b;
    }
    return reinterpret_cast<const float*>(views_[k].data + off % bytes);
  }
  static void read_b(void* context, size_t id, double* dst) {
    auto& self = *static_cast<LargeB*>(context);
    if (id == self.latest_id_)
      std::copy_n(self.latest_, self.d, dst);
    else
      std::copy_n(self.row(id), self.d, dst);
  }

 public:
  size_t n = 0, d = 0;
  explicit LargeB(const std::string& path) : views_(slots) {
    uint64_t shape[2];
#if defined(_WIN32)
    file_.reset(CreateFileA(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                            FILE_ATTRIBUTE_NORMAL, nullptr));
    DWORD got = 0;
    LARGE_INTEGER sz;
    if (file_.get() == INVALID_HANDLE_VALUE || !GetFileSizeEx(file_.get(), &sz) ||
        !ReadFile(file_.get(), shape, 16, &got, nullptr) || got != 16)
      throw std::runtime_error("cannot read " + path);
    size_ = size_t(sz.QuadPart);
#else
    struct stat info;
    fd_ = open(path.c_str(), O_RDONLY);
    if (fd_ < 0 || fstat(fd_, &info) || read(fd_, shape, 16) != 16)
      throw std::runtime_error("cannot read " + path);
    size_ = size_t(info.st_size);
#endif
    n = shape[0];
    d = shape[1];
    if (!n || n > 1'000'000 || d != DIM || size_ != 16 + n * d * 4)
      throw std::runtime_error("invalid B data");
    table_.assign(1 + size_ / bytes, -1);
#if defined(_WIN32)
    map_.reset(CreateFileMappingW(file_.get(), nullptr, PAGE_READONLY, 0, 0, nullptr));
    if (!map_) throw std::runtime_error("cannot map B input");
#endif
  }
#if !defined(_WIN32)
  ~LargeB() {
    if (fd_ >= 0) close(fd_);
  }
#endif
  void clear_cache() {
    for (auto& v : views_) v.reset();
    std::fill(table_.begin(), table_.end(), -1);
    next_ = 0;
    latest_id_ = SIZE_MAX;
    latest_ = nullptr;
  }
  // The driver owns a reusable row for the duration of an update. QT's
  // insert_id reads the current row synchronously before the next get.
  void get(size_t id, std::vector<double>& out) {
    if (out.size() != d) throw std::runtime_error("invalid row width");
    std::copy_n(row(id), d, out.data());
    latest_id_ = id;
    latest_ = out.data();
  }
  double diameter(const paper::Matrix& a) {
    double max_dist = 0;
    const float* anchor = a.row(0);
    for (size_t i = 0; i < a.n; ++i)
      max_dist = std::max(max_dist, l2_f32(anchor, a.row(i), int(d)));
    for (size_t i = 0; i < n; ++i) max_dist = std::max(max_dist, l2_f32(anchor, row(i), int(d)));
    return max_dist * 2.0;
  }
  void bind(QuadTree& qt, const paper::Matrix& a) {
    CoordAccess c;
    c.A = {a.rows, a.n};
    c.nB = int(n);
    c.dim = int(d);
    c.read_b = &read_b;
    c.context = this;
    qt.bind(c);
  }
};
