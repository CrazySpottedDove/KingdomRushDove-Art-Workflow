-- Input is a trusted local static animation table. No game or engine startup.
local chunk = assert(loadfile(arg[1]))
setfenv(chunk, {})
for animation, spec in pairs(chunk()) do
    if type(spec) == "table" and type(spec.prefix) == "string" then
        local order = {}
        local function add(i)
            order[#order + 1] = string.format("%s_%04d", spec.prefix, i)
        end
        if spec.frames then
            for _, n in ipairs(spec.frames) do add(n) end
        elseif spec.ranges or spec.from then
            for _, r in ipairs(spec.ranges or {{spec.from, spec.to}}) do
                for n = r[1], r[2] do add(n) end
            end
        end
        if #order > 0 then print(animation, table.concat(order, " ")) end
    end
end
