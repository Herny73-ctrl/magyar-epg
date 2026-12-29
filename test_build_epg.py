from build_epg import key, load, merge

assert key("Sport 1 (Hungary)") == key("Sport1 HD") == "sport1"
assert key("Film+ (Hungary)") != key("Film")
xml = b'''<tv><channel id="X.hu"><display-name>Izaura TV</display-name></channel>
<programme channel="X.hu" start="20300101000000 +0000" stop="20300101010000 +0000"><title>a</title></programme>
<channel id="Old.hu"><display-name>Old</display-name></channel>
<programme channel="Old.hu" start="20000101000000 +0000" stop="20000101010000 +0000"><title>b</title></programme></tv>'''
got = merge([("Izaura TV (1080p)", "Izaura TV (1080p)"), ("Old.hu", "Old")], [load(xml)], "20290101000000")
assert list(got) == ["Izaura TV (1080p)"]
print("ok")
