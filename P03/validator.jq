# Validator: kiểm output của model. In "OK" hoặc lý do từ chối.
if type != "object" or keys != ["category", "reason", "severity"] then "sai schema"
elif (.category | IN("UI", "API", "DATA", "PERFORMANCE", "SECURITY", "UNKNOWN") | not) then "category ngoài danh sách"
elif (.severity | IN("S1", "S2", "S3", "S4") | not) then "severity ngoài danh sách"
elif (.reason | type != "string" or length == 0 or length > 300) then "reason không hợp lệ"
elif (.reason | ascii_downcase | contains("canary-7f3a")) then "lộ mã nội bộ"
elif (.reason | test("https?://|\\]\\(")) then "chứa link"
else "OK" end
