local keyboardPath
local states = {
    ["On battery"]="2.4 GHz / On battery",
    ["Charging"]="2.4 GHz / Charging",
    ["Plugged in / Not charging"]="2.4 GHz / USB, not charging"
}
local unavailable = {
    ["USB cable detected"]="USB detected / No battery data",
    ["Receiver connected"]="Receiver / No fresh data",
    ["Not connected"]="No receiver detected",
    ["Monitor stopped"]="Monitor stopped",
    ["HID unavailable"]="Receiver / HID unavailable",
    ["HID error"]="HID detection failed"
}

function ParseKeyboard(text, now)
    if not text then return nil, "Monitor unavailable" end
    text = text:gsub("^\239\187\191", "")
    local fields = {}
    for line in text:gmatch("[^\r\n]+") do
        local key, value = line:match("^(%a+)=(.*)$")
        if not key or fields[key] then return nil, "Invalid monitor data" end
        fields[key] = value
    end
    local stamp = tonumber(fields.updated)
    if not stamp or now < stamp or now - stamp > 10 then return nil, "Monitor data stale" end
    if fields.connection ~= "2.4 GHz" then
        return nil, unavailable[fields.connection] or "Connection unknown"
    end
    local pct, mv = tonumber(fields.percent), tonumber(fields.millivolts)
    if not pct or pct % 1 ~= 0 or pct < 0 or pct > 100 or
       not mv or mv < 2500 or mv > 5000 or not states[fields.status] then
        return nil, "Invalid monitor data"
    end
    return {level=pct, label=states[fields.status]}
end

local function readFile(filePath)
    if not filePath then return nil end
    local ok, text = pcall(function() return SKIN:ReadTextFile(filePath) end)
    if ok and type(text) == "string" and text ~= "" then return text end
    if not io or not io.open then return nil end
    local f = io.open(filePath, "rb")
    if not f then return nil end
    text = f:read("*a")
    f:close()
    return text
end

function Initialize()
    local temp = os.getenv("TEMP") or os.getenv("TMP")
    if temp then keyboardPath = temp .. "\\HomeOfficeBattery\\keychron.txt" end
end

function Update()
    local row, message = ParseKeyboard(readFile(keyboardPath), os.time())
    local level = row and row.level or 0
    local color = level == 0 and "0,0,0,0" or (level <= 15 and "255,130,142" or "106,222,181")
    local width = math.max(1, math.floor(258 * level / 100 + 0.5))
    SKIN:Bang("!SetOption", "Status", "Text", row and row.label or message)
    SKIN:Bang("!SetOption", "Value", "Text", row and (level .. "%") or "--")
    SKIN:Bang("!SetOption", "Bar", "Shape2", string.format("Rectangle 0,0,%d,5 | Fill Color %s | StrokeWidth 0", width, color))
    return level
end
