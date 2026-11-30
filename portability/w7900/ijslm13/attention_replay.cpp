#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"

#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr size_t max_bytes = 64 * 1024 * 1024;

struct capture_source {
    ggml_tensor * tensor = nullptr;
    size_t offset = 0;
    size_t count = 0;
};

capture_source source(std::istream & in, ggml_context * ctx) {
    int type = 0;
    if (!(in >> type)) {
        throw std::runtime_error("missing source type");
    }
    if (type == -1) {
        return {};
    }
    if (type != GGML_TYPE_F32 && type != GGML_TYPE_F16 && type != GGML_TYPE_BF16) {
        throw std::runtime_error("replay supports float inputs only");
    }
    const auto dtype = static_cast<ggml_type>(type);
    std::array<int64_t, 4> ne{};
    std::array<size_t, 4> nb{};
    size_t view_offset = 0;
    capture_source result;
    for (auto & value : ne) {
        if (!(in >> value) || value < 1 || value > 8192) {
            throw std::runtime_error("invalid source shape");
        }
    }
    for (auto & value : nb) {
        if (!(in >> value) || value > max_bytes) {
            throw std::runtime_error("invalid source stride");
        }
    }
    if (!(in >> view_offset >> result.offset >> result.count)
            || result.count == 0 || result.count > max_bytes || view_offset > max_bytes
            || nb[0] != ggml_type_size(dtype)) {
        throw std::runtime_error("unsupported source span");
    }
    const auto type_size = ggml_type_size(dtype);
    size_t expected = type_size;
    for (size_t axis = 0; axis < ne.size(); ++axis) {
        expected += static_cast<size_t>(ne[axis] - 1) * nb[axis];
    }
    if (expected != result.count) {
        throw std::runtime_error("descriptor does not cover the full strided span");
    }
    ggml_tensor * owner = ggml_new_tensor_1d(ctx, dtype, (view_offset + result.count + type_size - 1) / type_size);
    result.tensor = ggml_view_4d(ctx, owner, ne[0], ne[1], ne[2], ne[3], nb[1], nb[2], nb[3], view_offset);
    return result;
}
} // namespace

int main(int argc, char ** argv) {
    if (argc != 7 && argc != 8) {
        std::cerr << "usage: <backend-module-dir> <device> <layout.txt> <inputs.bin> <repeats> <output-prefix> [non-fused]\n";
        return 2;
    }
    try {
        const bool non_fused = argc == 8;
        if (non_fused && std::string(argv[7]) != "non-fused") {
            throw std::runtime_error("unknown algorithm");
        }
        const auto repeats = std::stoi(argv[5]);
        if (repeats < 1 || repeats > 32) {
            throw std::runtime_error("repeats must be in [1, 32]");
        }
        ggml_backend_load_all_from_path(argv[1]);
        auto device = ggml_backend_dev_by_name(argv[2]);
        if (!device) {
            throw std::runtime_error("requested device unavailable");
        }
        std::unique_ptr<ggml_backend, decltype(&ggml_backend_free)>
            backend(ggml_backend_dev_init(device, nullptr), ggml_backend_free);
        std::unique_ptr<ggml_context, decltype(&ggml_free)>
            ctx(ggml_init({ggml_tensor_overhead() * 32 + ggml_graph_overhead(), nullptr, true}), ggml_free);
        std::ifstream layout(argv[3]);
        std::ifstream inputs(argv[4], std::ios::binary);
        std::string schema;
        if (!backend || !ctx || !inputs || !(layout >> schema) || schema != "IJSLM13-ATTENTION-1") {
            throw std::runtime_error("backend, context or capture unavailable");
        }
        std::array<int32_t, GGML_MAX_OP_PARAMS / sizeof(int32_t)> params{};
        for (auto & word : params) {
            if (!(layout >> word)) {
                throw std::runtime_error("missing operator parameter word");
            }
        }
        std::array<capture_source, 5> sources{};
        for (auto & input : sources) {
            input = source(layout, ctx.get());
        }
        if (!sources[0].tensor || !sources[1].tensor || !sources[2].tensor || layout >> schema) {
            throw std::runtime_error("invalid attention inputs or trailing layout data");
        }
        std::array<float, 3> floats{};
        std::memcpy(floats.data(), params.data(), sizeof(floats));
        ggml_tensor * result = nullptr;
        if (non_fused) {
            if (!sources[3].tensor || sources[4].tensor || floats[2] != 0.0f) {
                throw std::runtime_error("non-fused reference requires mask, no sinks and no softcap");
            }
            auto * kq = ggml_mul_mat(ctx.get(), sources[1].tensor, sources[0].tensor);
            ggml_prec_set_acc(kq, GGML_PREC_BF16);
            auto * mask = ggml_cast(ctx.get(), sources[3].tensor, GGML_TYPE_F32);
            auto * probabilities = ggml_soft_max_ext(ctx.get(), kq, mask, floats[0], floats[1]);
            auto * value = ggml_cont(ctx.get(), ggml_transpose(ctx.get(), sources[2].tensor));
            auto * weighted = ggml_mul_mat(ctx.get(), value, probabilities);
            result = ggml_cont(ctx.get(), ggml_permute(ctx.get(), weighted, 0, 2, 1, 3));
        } else {
            result = ggml_flash_attn_ext(ctx.get(), sources[0].tensor, sources[1].tensor, sources[2].tensor,
                                         sources[3].tensor, floats[0], floats[1], floats[2]);
            if (sources[4].tensor) {
                ggml_flash_attn_ext_add_sinks(result, sources[4].tensor);
            }
            std::memcpy(result->op_params, params.data(), sizeof(params));
        }
        if (!ggml_backend_dev_supports_op(device, result)) {
            throw std::runtime_error("requested device does not support this graph");
        }
        auto * graph = ggml_new_graph(ctx.get());
        ggml_build_forward_expand(graph, result);
        std::unique_ptr<ggml_backend_buffer, decltype(&ggml_backend_buffer_free)>
            buffer(ggml_backend_alloc_ctx_tensors(ctx.get(), backend.get()), ggml_backend_buffer_free);
        if (!buffer) {
            throw std::runtime_error("capture tensors could not be allocated");
        }
        ggml_backend_buffer_clear(buffer.get(), 0);
        for (const auto & input : sources) {
            if (!input.tensor) {
                continue;
            }
            std::vector<char> span(input.count);
            inputs.seekg(static_cast<std::streamoff>(input.offset));
            if (!inputs.read(span.data(), static_cast<std::streamsize>(span.size()))) {
                throw std::runtime_error("captured tensor span is truncated");
            }
            ggml_backend_tensor_set(input.tensor, span.data(), 0, span.size());
        }
        std::vector<char> output(ggml_nbytes(result));
        for (int repeat = 0; repeat < repeats; ++repeat) {
            if (ggml_backend_graph_compute(backend.get(), graph) != GGML_STATUS_SUCCESS) {
                throw std::runtime_error("operator compute failed");
            }
            ggml_backend_tensor_get(result, output.data(), 0, output.size());
            std::ofstream file(std::string(argv[6]) + "-" + std::to_string(repeat) + ".f32", std::ios::binary);
            if (!file.write(output.data(), static_cast<std::streamsize>(output.size()))) {
                throw std::runtime_error("operator output could not be preserved");
            }
        }
        return 0;
    } catch (const std::exception & error) {
        std::cerr << error.what() << "\n";
        return 1;
    }
}
