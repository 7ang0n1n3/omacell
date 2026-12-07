function empty() {
    return { phase: "loading", radio: false, hardware: false, present: false,
        connected: false, profiles: [], signal: null, gps: "unknown", warnings: [], error: "" };
}
function parse(text) {
    if (!text || text.length > 65536) throw new Error("Invalid status size");
    var value = JSON.parse(text);
    if (!value || typeof value !== "object" || typeof value.phase !== "string"
        || !Array.isArray(value.profiles) || value.profiles.length > 32)
        throw new Error("Invalid status response");
    var result = empty();
    Object.keys(value).forEach(function(key) { result[key] = value[key]; });
    return result;
}
// Host tooltips can use AutoText. Neutralize markup at that boundary.
function safeText(value) {
    return String(value || "").slice(0, 360).replace(/&/g, "＆").replace(/</g, "‹").replace(/>/g, "›");
}
function icon(data) {
    if (!data.radio || !data.present) return "󰢿";
    if (!data.connected) return "󰡕";
    if (data.signal === null || data.signal === undefined) return "󰢾";
    return data.signal >= 65 ? "󰢾" : data.signal >= 35 ? "󰢽" : "󰢼";
}
function bytes(value, format) {
    if (typeof value !== "number" || !isFinite(value) || value < 0) return "--";
    var units = ["B", "KiB", "MiB", "GiB", "TiB"];
    var index = 0;
    while (value >= 1024 && index < units.length - 1) { value /= 1024; index++; }
    return format(value, index ? 1 : 0) + " " + units[index];
}
if (typeof module !== "undefined") module.exports = { empty: empty, parse: parse, safeText: safeText, icon: icon, bytes: bytes };

function needsGps(status, now, retryAt) {
    return status.connected === true && status.radio === true && status.gps === "disabled" && now >= retryAt;
}
if (typeof module !== "undefined") module.exports.needsGps = needsGps;
