-- Compare both engine binary formats to the trusted, freshly emitted atlas table.
local atlas = require("lib.klove.atlas_binary")
local expected = assert(loadfile(arg[1]))()
local file = assert(io.open(arg[2], "rb"))
local raw = file:read("*a")
file:close()
assert(atlas.is_binary(raw))
local info = atlas.unpack(raw)
local function check(a, b, n, key)
    for i = 1, n do assert(a[i] == b[i], key) end
end
for i = 1, info.count do
    local key, value = info.keys[i], info.values[i]
    local row = assert(expected[key], key)
    assert(value[1] == arg[3], key)
    check(value[2], row.f_quad, 4, key)
    check({value[2][5], value[2][6]}, row.a_size, 2, key)
    check(value[3], row.trim, 2, key)
    assert(math.abs(value[4] - row.ref_scale) < 1e-6, key)
    check(value[5], row.size, 2, key)
    assert(value[6] == nil, key)
    expected[key] = nil
end
assert(not next(expected), "Missing keys in " .. arg[2])
