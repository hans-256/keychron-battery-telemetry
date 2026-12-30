dofile("rainmeter/KeychronBattery/Battery.lua")
local sample = "updated=100\r\nconnection=2.4 GHz\r\npercent=0\r\nmillivolts=3300\r\nstatus=Charging\r\n"
assert(ParseKeyboard(sample,110).level == 0)
assert(ParseKeyboard(sample,111) == nil)
assert(ParseKeyboard(sample,99) == nil)
assert(ParseKeyboard(sample:gsub("percent=0","percent=101"),105) == nil)
local _, status = ParseKeyboard("updated=100\nconnection=Receiver connected\n",101)
assert(status == "Receiver / No fresh data")

-- Exercise the Rainmeter entry points with independent, simulated files.
local output = {}
local clock = os.time
os.time = function() return 105 end
local temp = os.getenv
os.getenv = function() return "T" end
SKIN = {}
function SKIN:Bang(_, meter, option, value) output[meter..option] = value end
function SKIN:ReadTextFile(path)
    if path == "T\\HomeOfficeBattery\\keychron.txt" then return sample end
    return nil
end
Initialize()
Update()
assert(output.ValueText == "0%")
assert(output.StatusText == "2.4 GHz / Charging")
os.time = function() return 111 end
Update()
assert(output.ValueText == "--")
os.time, os.getenv = clock, temp

-- External power is distinct from an active charging indication, even at 100%.
local full = sample:gsub("percent=0", "percent=100"):gsub("3300", "4192")
assert(ParseKeyboard(full,105).label == "2.4 GHz / Charging")
local plugged = full:gsub("Charging", "Plugged in / Not charging")
assert(ParseKeyboard(plugged,105).label == "2.4 GHz / USB, not charging")
assert(ParseKeyboard(plugged,111) == nil)
