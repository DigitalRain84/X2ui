-- X2ui RainViewer controller
-- Stable single-render queue: viewport actions update immediately, while only
-- the newest requested viewport is rendered after a short debounce.

local canvasW = 1536
local canvasH = 1536
local viewW = 593
local viewH = 502
local baseX = 0
local baseY = 0
local minZoom = 3.0
local maxZoom = 18.0
local zoomStep = 0.25
local frameCount = 5

local viewLat = 0.0
local viewLon = 0.0
local viewZoom = 7.0

local activeLat = 0.0
local activeLon = 0.0
local activeZoom = 7.0
local activeBuffer = 'A'

local cropX = 0.0
local cropY = 0.0
local cropW = 593.0
local cropH = 502.0

local renderBusy = false
local inFlight = nil
local pendingTarget = nil
local pendingForce = false
local requestSequence = 0
local sessionId = ''
local initialized = false

local radarOpacity = 82
local paletteIndex = 0
local frameTimes = { '--', '--', '--', '--', '--' }
local forecastExpanded = true
local alertMode = false

local paletteNames = {
    'Universal Blue',
    'Map Highlights',
    'Greyscale'
}

-- 0: native downloaded multicolor; 1: theme-controlled Map Highlights;
-- 2: white / greyscale. White tint on mode 0 is an identity tint, not a
-- conversion to white.
local paletteGreyscale = { 0, 1, 1 }
local paletteTint = {
    '255,255,255',
    '#RadarMapTint#',
    '255,255,255'
}

local function numberVariable(name, fallback)
    local raw = SKIN:GetVariable(name, tostring(fallback))
    local value = tonumber(raw)
    -- viewport size is written as a formula, e.g. (593*#Scale#)
    if value == nil and raw and raw:match('^%s*%(') then value = tonumber(SKIN:ParseFormula(raw)) end
    if value == nil then return fallback end
    return value
end

local function stringVariable(name, fallback)
    local value = SKIN:GetVariable(name, fallback or '')
    if value == nil or value == '' then return fallback or '' end
    return tostring(value)
end

local function clamp(value, low, high)
    if value < low then return low end
    if value > high then return high end
    return value
end

-- Radar appearance model:
--   palette 0 = native RainViewer multicolor (pass-through)
--   palette 1 = X2UI Map Highlights tint
--   palette 2 = white / greyscale
-- RVRadarAlpha is the ONE global opacity control for every mode. Theme colors
-- may contain their own alpha component, so strip that alpha before ImageTint
-- or the tinted modes would receive opacity twice and look more transparent
-- than the native multicolor radar at the same opacity setting.
local function rgbOnly(value)
    local text = tostring(value or '')
    local r, g, b = text:match('^%s*([^,]+)%s*,%s*([^,]+)%s*,%s*([^,]+)')
    if r ~= nil and g ~= nil and b ~= nil then
        return r .. ',' .. g .. ',' .. b
    end

    local compact = text:gsub('#', ''):gsub('%s+', '')
    if compact:match('^%x%x%x%x%x%x%x%x$') then
        return compact:sub(1, 6)
    end
    return text
end

local function normalizeLongitude(lon)
    while lon < -180.0 do lon = lon + 360.0 end
    while lon >= 180.0 do lon = lon - 360.0 end
    return lon
end

local function latLonToWorld(lat, lon, zoom)
    lat = clamp(lat, -85.05112878, 85.05112878)
    lon = normalizeLongitude(lon)
    local worldSize = 256.0 * (2.0 ^ zoom)
    local x = ((lon + 180.0) / 360.0) * worldSize
    local latRad = math.rad(lat)
    local mercator = math.log(math.tan(latRad) + (1.0 / math.cos(latRad)))
    local y = (1.0 - (mercator / math.pi)) * 0.5 * worldSize
    return x, y, worldSize
end

local function worldToLatLon(x, y, zoom)
    local worldSize = 256.0 * (2.0 ^ zoom)
    x = x % worldSize
    y = clamp(y, 0.0, worldSize)
    local lon = (x / worldSize) * 360.0 - 180.0
    local n = math.pi - (2.0 * math.pi * y / worldSize)
    local lat = math.deg(math.atan(0.5 * (math.exp(n) - math.exp(-n))))
    return lat, normalizeLongitude(lon)
end

local function wrappedDelta(target, origin, worldSize)
    local delta = target - origin
    if delta > worldSize / 2.0 then delta = delta - worldSize end
    if delta < -worldSize / 2.0 then delta = delta + worldSize end
    return delta
end

local function setVariable(name, value)
    SKIN:Bang('!SetVariable', name, tostring(value))
end

local function absolutePath(variablePath)
    return SKIN:MakePathAbsolute(SKIN:ReplaceVariables(variablePath))
end

local function settingsFile()
    return absolutePath('#CURRENTPATH#RainViewer\\RainViewerSettings.inc')
end

local function weatherVariablesFile()
    return absolutePath('#@#WeatherVariables.inc')
end

local function persistSetting(key, value)
    SKIN:Bang('!WriteKeyValue', 'Variables', key, tostring(value), settingsFile())
end

local function persistWeatherVariable(key, value)
    SKIN:Bang('!WriteKeyValue', 'Variables', key, tostring(value), weatherVariablesFile())
end

local function setStatus(text)
    setVariable('RVStatusText', text or '')
    if text == nil or text == '' then
        SKIN:Bang('!HideMeter', 'RVStatus')
    else
        SKIN:Bang('!ShowMeter', 'RVStatus')
        SKIN:Bang('!UpdateMeter', 'RVStatus')
    end
    SKIN:Bang('!Redraw')
end

local function sameView(a, b)
    if a == nil or b == nil then return false end
    return math.abs(a.lat - b.lat) < 0.0000005
       and math.abs(normalizeLongitude(a.lon - b.lon)) < 0.0000005
       and math.abs(a.zoom - b.zoom) < 0.0001
end

local function desiredTarget()
    return { lat = viewLat, lon = viewLon, zoom = viewZoom }
end

local function activeTarget()
    return { lat = activeLat, lon = activeLon, zoom = activeZoom }
end

local function centerCrop()
    cropW = viewW
    cropH = viewH
    cropX = (canvasW - cropW) / 2.0
    cropY = (canvasH - cropH) / 2.0
end

-- With the seven-day forecast open, the usable visual focus is the map area
-- to the left of the forecast panel. Shift the rendered map center east by
-- half the occupied right-side width so the selected location lands in the
-- center of that unobstructed area.
local function forecastFocusShift()
    local panelX = clamp(numberVariable('RVForecastPanelX', 325.0), 0.0, viewW)
    return math.max(0.0, (viewW - panelX) / 2.0)
end

local function shiftViewPixels(dx, dy)
    local centerX, centerY = latLonToWorld(viewLat, viewLon, viewZoom)
    viewLat, viewLon = worldToLatLon(centerX + (tonumber(dx) or 0.0), centerY + (tonumber(dy) or 0.0), viewZoom)
end

local function resetLocationView(useForecastFocus)
    viewLat = numberVariable('Lat', 0)
    viewLon = numberVariable('Long', 0)
    if viewLat == 0 and viewLon == 0 then
        local manual = (SKIN:GetVariable('LocationMode', '') or ''):lower() == 'manual'
        local la = numberVariable(manual and 'ManualLat' or 'IPLat', 0)
        local lo = numberVariable(manual and 'ManualLong' or 'IPLong', 0)
        SKIN:Bang('!Log', 'X2UI radar: Lat / Long read as 0 (Lat="' .. tostring(SKIN:GetVariable('Lat', '?')) .. '", Long="' ..
            tostring(SKIN:GetVariable('Long', '?')) .. '"); using the ' .. (manual and 'manual' or 'IP') .. ' location instead', 'Warning')
        if la ~= 0 or lo ~= 0 then viewLat, viewLon = la, lo end
    end
    viewZoom = clamp(numberVariable('RVDefaultZoom', 7.0), minZoom, maxZoom)
    if useForecastFocus then
        shiftViewPixels(forecastFocusShift(), 0.0)
    end
    centerCrop()
end

local function fitDesiredToActive()
    local newW = viewW / (2.0 ^ (viewZoom - activeZoom))
    local newH = viewH / (2.0 ^ (viewZoom - activeZoom))
    if newW > canvasW or newH > canvasH or newW < 1.0 or newH < 1.0 then
        return false
    end

    local activeX, activeY, worldSize = latLonToWorld(activeLat, activeLon, activeZoom)
    local targetX, targetY = latLonToWorld(viewLat, viewLon, activeZoom)
    local dx = wrappedDelta(targetX, activeX, worldSize)
    local dy = targetY - activeY
    local newX = canvasW / 2.0 + dx - newW / 2.0
    local newY = canvasH / 2.0 + dy - newH / 2.0

    if newX < 0.0 or newY < 0.0 or (newX + newW) > canvasW or (newY + newH) > canvasH then
        return false
    end

    cropX, cropY, cropW, cropH = newX, newY, newW, newH
    return true
end

local function publishViewport(updateMap)
    setVariable('RVViewZoom', string.format('%.2f', viewZoom))
    setVariable('RVZoomLabel', string.format('Z%.2f', viewZoom))

    if updateMap then
        setVariable('RVCropX', string.format('%.3f', cropX))
        setVariable('RVCropY', string.format('%.3f', cropY))
        setVariable('RVCropW', string.format('%.3f', cropW))
        setVariable('RVCropH', string.format('%.3f', cropH))
        SKIN:Bang('!UpdateMeterGroup', 'RadarMap')
    end

    SKIN:Bang('!UpdateMeasure', 'SubZ')
    SKIN:Bang('!UpdateMeter', 'RVZoomText')
    SKIN:Bang('!Redraw')
end

local function publishOpacity()
    radarOpacity = math.floor(clamp(radarOpacity, 0, 100) + 0.5)
    local alpha = math.floor((radarOpacity * 255.0 / 100.0) + 0.5)
    setVariable('RVRadarOpacity', radarOpacity)
    setVariable('RVRadarAlpha', alpha)
    SKIN:Bang('!UpdateMeter', 'DisplayRadar')
    SKIN:Bang('!Redraw')
end

local function publishPalette()
    paletteIndex = math.floor(paletteIndex) % #paletteNames
    setVariable('RVPaletteIndex', paletteIndex)
    local selectedIndex = paletteIndex + 1
    local selectedTint = rgbOnly(SKIN:ReplaceVariables(paletteTint[selectedIndex]))

    setVariable('RVPaletteName', paletteNames[selectedIndex])
    setVariable('RVGreyscale', paletteGreyscale[selectedIndex])
    setVariable('RVTint', selectedTint)
    SKIN:Bang('!UpdateMeter', 'DisplayRadar')
    SKIN:Bang('!Redraw')
end

local function nextRequestId()
    requestSequence = requestSequence + 1
    return sessionId .. '-' .. tostring(requestSequence)
end

local function splitPipe(text)
    local result = {}
    if text == nil then return result end
    text = text:gsub('^%s+', ''):gsub('%s+$', '')
    for field in string.gmatch(text .. '|', '(.-)|') do
        result[#result + 1] = field
    end
    return result
end

local function startRender(target)
    if renderBusy then
        pendingTarget = target
        return
    end

    renderBusy = true
    pendingTarget = nil

    local buffer = (activeBuffer == 'A') and 'B' or 'A'
    local requestId = nextRequestId()
    inFlight = {
        id = requestId,
        lat = clamp(tonumber(target.lat) or viewLat, -85.05112878, 85.05112878),
        lon = normalizeLongitude(tonumber(target.lon) or viewLon),
        zoom = clamp(tonumber(target.zoom) or viewZoom, minZoom, maxZoom),
        buffer = buffer
    }

    setVariable('RVCenterLat', string.format('%.8f', inFlight.lat))
    setVariable('RVCenterLon', string.format('%.8f', inFlight.lon))
    setVariable('RVRenderedZoom', string.format('%.4f', inFlight.zoom))
    setVariable('RVRenderBuffer', inFlight.buffer)
    setVariable('RVRequestId', inFlight.id)

    setStatus(string.format('LOADING...', inFlight.zoom))
    SKIN:Bang('!UpdateMeasure', 'RVRenderer')
    SKIN:Bang('!CommandMeasure', 'RVRenderer', 'Run')
end

local function queueRender(force, immediate)
    pendingTarget = desiredTarget()
    if force then pendingForce = true end

    if renderBusy then return end

    if immediate then
        CommitPendingRender()
    else
        SKIN:Bang('!CommandMeasure', 'RVRenderDebounce', 'Stop 1')
        SKIN:Bang('!CommandMeasure', 'RVRenderDebounce', 'Execute 1')
    end
end

function CommitPendingRender()
    if renderBusy then return end
    if pendingTarget == nil then return end

    local target = pendingTarget
    pendingTarget = nil
    local force = pendingForce
    pendingForce = false

    if not force and sameView(target, activeTarget()) then return end
    startRender(target)
end

function Initialize()
    if initialized then return end
    initialized = true

    math.randomseed(os.time())
    sessionId = tostring(os.time()) .. '-' .. tostring(math.random(100000, 999999))

    canvasW = math.floor(numberVariable('RVCanvasW', 1536))
    canvasH = math.floor(numberVariable('RVCanvasH', 1536))
    viewW = numberVariable('RVViewportW', 593)
    viewH = numberVariable('RVViewportH', 532)
    baseX = numberVariable('BaseX', 0)
    baseY = numberVariable('BaseY', 0)
    minZoom = numberVariable('RVMinZoom', 3.0)
    maxZoom = numberVariable('RVMaxZoom', 18.0)
    zoomStep = numberVariable('RVZoomStep', 0.25)
    frameCount = math.floor(numberVariable('RVFrameCount', 5))

    forecastExpanded = numberVariable('ForecastVisible', 1) == 1
    alertMode = false
    resetLocationView(forecastExpanded)

    activeLat = viewLat
    activeLon = viewLon
    activeZoom = viewZoom
    activeBuffer = stringVariable('RVBuffer', 'A')
    if activeBuffer ~= 'A' and activeBuffer ~= 'B' then activeBuffer = 'A' end

    radarOpacity = numberVariable('RVRadarOpacity', 82)
    paletteIndex = math.floor(numberVariable('RVPaletteIndex', 1)) % #paletteNames

    centerCrop()
    publishViewport(true)
    publishOpacity()
    publishPalette()
    queueRender(true, true)
end

function RenderComplete()
    local completed = inFlight
    local measure = SKIN:GetMeasure('RVRenderer')
    local output = ''
    if measure ~= nil then output = measure:GetStringValue() or '' end
    local parts = splitPipe(output)

    renderBusy = false
    inFlight = nil

    if completed == nil then return end

    local success = (#parts >= 3 and parts[1] == 'OK' and parts[2] == completed.id)
    if success then
        activeLat = completed.lat
        activeLon = completed.lon
        activeZoom = completed.zoom
        activeBuffer = parts[3]
        if activeBuffer ~= 'A' and activeBuffer ~= 'B' then
            activeBuffer = completed.buffer
        end

        setVariable('RVBuffer', activeBuffer)
        for i = 1, frameCount do
            frameTimes[i] = parts[i + 3] or '--'
            setVariable('RVTime' .. tostring(i - 1), frameTimes[i])
        end

        if not fitDesiredToActive() then centerCrop() end
        publishViewport(true)
        publishOpacity()
        publishPalette()
        SKIN:Bang('!UpdateMeasure', 'MeasureRadarTimestampSwitcher')
        SKIN:Bang('!UpdateMeter', 'MeterRadarTimestamp')
        setStatus('')
    else
        local message = parts[3] or output or 'Unknown RainViewer error'
        setStatus('RADAR ERROR: ' .. message)
    end

    local hasPending = pendingTarget ~= nil
    if success and (hasPending or not sameView(desiredTarget(), activeTarget())) then
        pendingTarget = desiredTarget()
        CommitPendingRender()
    elseif (not success) and hasPending then
        CommitPendingRender()
    end
end

local function zoomAt(delta, mouseX, mouseY)
    local targetZoom = clamp(viewZoom + (tonumber(delta) or 0.0), minZoom, maxZoom)
    if math.abs(targetZoom - viewZoom) < 0.0001 then return end

    local fx = 0.5
    local fy = 0.5
    if mouseX ~= nil and mouseY ~= nil then
        fx = clamp(((tonumber(mouseX) or (baseX + viewW / 2.0)) - baseX) / viewW, 0.0, 1.0)
        fy = clamp(((tonumber(mouseY) or (baseY + viewH / 2.0)) - baseY) / viewH, 0.0, 1.0)
    end

    local centerX, centerY = latLonToWorld(viewLat, viewLon, viewZoom)
    local anchorX = centerX + (fx - 0.5) * viewW
    local anchorY = centerY + (fy - 0.5) * viewH
    local anchorLat, anchorLon = worldToLatLon(anchorX, anchorY, viewZoom)

    local targetAnchorX, targetAnchorY = latLonToWorld(anchorLat, anchorLon, targetZoom)
    local targetCenterX = targetAnchorX - (fx - 0.5) * viewW
    local targetCenterY = targetAnchorY - (fy - 0.5) * viewH
    viewLat, viewLon = worldToLatLon(targetCenterX, targetCenterY, targetZoom)
    viewZoom = targetZoom

    local previewed = fitDesiredToActive()
    publishViewport(previewed)
    queueRender(false, false)
end

function ZoomIn(mouseX, mouseY)
    zoomAt(zoomStep, mouseX, mouseY)
end

function ZoomOut(mouseX, mouseY)
    zoomAt(-zoomStep, mouseX, mouseY)
end

function ZoomButton(delta)
    zoomAt(tonumber(delta) or 0.0, nil, nil)
end

function Pan(dx, dy)
    dx = tonumber(dx) or 0.0
    dy = tonumber(dy) or 0.0
    local amount = math.max(64.0, math.min(viewW, viewH) * 0.16)
    local centerX, centerY = latLonToWorld(viewLat, viewLon, viewZoom)
    viewLat, viewLon = worldToLatLon(centerX + dx * amount, centerY + dy * amount, viewZoom)

    local previewed = fitDesiredToActive()
    publishViewport(previewed)
    queueRender(false, false)
end

function RefreshData()
    queueRender(true, true)
end

function SetLocation(lat, lon)
    local newLat = tonumber(lat)
    local newLon = tonumber(lon)
    if newLat == nil or newLon == nil then return end

    viewLat = clamp(newLat, -85.05112878, 85.05112878)
    viewLon = normalizeLongitude(newLon)
    viewZoom = clamp(numberVariable('RVDefaultZoom', 7.0), minZoom, maxZoom)
    if forecastExpanded and not alertMode then
        shiftViewPixels(forecastFocusShift(), 0.0)
    end

    centerCrop()
    publishViewport(true)
    queueRender(true, true)
end

function ResetView()
    resetLocationView(forecastExpanded and not alertMode)
    publishViewport(true)
    queueRender(true, true)
end

function SetForecastExpanded(value)
    local expanded = tonumber(value) == 1
    if alertMode then
        forecastExpanded = expanded
        return
    end
    if expanded == forecastExpanded then return end

    local shift = forecastFocusShift()
    shiftViewPixels(expanded and shift or -shift, 0.0)
    forecastExpanded = expanded

    local previewed = fitDesiredToActive()
    publishViewport(previewed)
    queueRender(false, false)
end

function SetAlertMode(value)
    local enabled = tonumber(value) == 1
    alertMode = enabled

    if enabled then
        forecastExpanded = false
        resetLocationView(false)
    else
        forecastExpanded = true
        resetLocationView(true)
    end

    publishViewport(true)
    queueRender(true, true)
end

function CyclePalette()
    paletteIndex = (paletteIndex + 1) % #paletteNames
    publishPalette()
    persistWeatherVariable('RVPaletteIndex', tostring(paletteIndex))
end

function SetDefaultZoom(value, applyNow)
    local numeric = tonumber(value)
    if numeric == nil then return end

    numeric = clamp(numeric, minZoom, maxZoom)
    numeric = math.floor(numeric * 4.0 + 0.5) / 4.0
    setVariable('RVDefaultZoom', string.format('%.2f', numeric))
    persistSetting('RVDefaultZoom', string.format('%.2f', numeric))

    if tonumber(applyNow) == 1 then
        viewZoom = numeric
        viewLat = numberVariable('Lat', viewLat)
        viewLon = numberVariable('Long', viewLon)
        if forecastExpanded and not alertMode then
            shiftViewPixels(forecastFocusShift(), 0.0)
        end
        centerCrop()
        publishViewport(true)
        queueRender(true, true)
    end
end

function AdjustDefaultZoom(delta)
    SetDefaultZoom(numberVariable('RVDefaultZoom', 7.0) + (tonumber(delta) or 0.0), 1)
end

function SetOpacity(value)
    local numeric = tonumber(tostring(value or ''):match('[-+]?%d+%.?%d*'))
    if numeric == nil then
        setStatus('RADAR OPACITY MUST BE A NUMBER FROM 0 TO 100.')
        return
    end

    radarOpacity = math.floor(clamp(numeric, 0, 100) + 0.5)
    persistWeatherVariable('RVRadarOpacity', tostring(radarOpacity))
    publishOpacity()
    setStatus('')
end

function AdjustOpacity(delta)
    SetOpacity(radarOpacity + (tonumber(delta) or 0.0))
end


-- ---------------------------------------------------------------------------
-- X2ui patch: load a generated [Variables] .inc file (ForecastDetail.inc,
-- WeatherAlert.inc) into the running skin with !SetVariable, so the skin no
-- longer has to refresh itself (a refresh restarted the radar render and
-- re-fetched the weather). Handles UTF-16 LE (BOM) and UTF-8 files.
-- ---------------------------------------------------------------------------
local function utf8char(cp)
    if cp < 0x80 then return string.char(cp) end
    if cp < 0x800 then
        return string.char(0xC0 + math.floor(cp / 0x40), 0x80 + (cp % 0x40))
    end
    if cp < 0x10000 then
        return string.char(0xE0 + math.floor(cp / 0x1000), 0x80 + (math.floor(cp / 0x40) % 0x40), 0x80 + (cp % 0x40))
    end
    return string.char(0xF0 + math.floor(cp / 0x40000), 0x80 + (math.floor(cp / 0x1000) % 0x40),
        0x80 + (math.floor(cp / 0x40) % 0x40), 0x80 + (cp % 0x40))
end

local function decodeIncText(raw)
    if raw:sub(1, 2) == '\255\254' then
        local out, i, n = {}, 3, #raw
        while i < n do
            local cp = raw:byte(i) + raw:byte(i + 1) * 256
            i = i + 2
            if cp >= 0xD800 and cp <= 0xDBFF and i < n then
                local lo = raw:byte(i) + raw:byte(i + 1) * 256
                if lo >= 0xDC00 and lo <= 0xDFFF then
                    cp = 0x10000 + (cp - 0xD800) * 0x400 + (lo - 0xDC00)
                    i = i + 2
                end
            end
            out[#out + 1] = utf8char(cp)
        end
        return table.concat(out)
    end
    if raw:sub(1, 3) == '\239\187\191' then return raw:sub(4) end
    return raw
end

function LoadIncFile(fileName)
    local path = absolutePath('#CURRENTPATH#RainViewer\\' .. tostring(fileName or ''))
    local handle = io.open(path, 'rb')
    if handle == nil then return 0 end
    local raw = handle:read('*a') or ''
    handle:close()
    local count = 0
    for line in decodeIncText(raw):gmatch('[^\r\n]+') do
        if not line:match('^%s*[;%[]') then
            local key, value = line:match('^%s*([^=]-)%s*=(.*)$')
            if key ~= nil and key ~= '' then
                SKIN:Bang('!SetVariable', key, value)
                count = count + 1
            end
        end
    end
    return count
end
