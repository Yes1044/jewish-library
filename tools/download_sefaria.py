import urllib.request, urllib.parse, json, os
prefixes = ["json/Tanakh/", "json/Mishnah/", "json/Talmud/", "json/Kabbalah/"]
for prefix in prefixes:
    token = ""
    while True:
        url = f"https://storage.googleapis.com/storage/v1/b/sefaria-export/o?prefix={urllib.parse.quote(prefix)}&maxResults=1000" + (f"&pageToken={token}" if token else "")
        data = json.load(urllib.request.urlopen(url))
        for item in data.get("items", []):
            name = item["name"]
            if name.endswith("/"):
                continue
            dest = os.path.join("Sefaria-Export", name)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            urllib.request.urlretrieve(f"https://storage.googleapis.com/sefaria-export/{urllib.parse.quote(name)}", dest)
        token = data.get("nextPageToken", "")
        if not token:
            break
    print(f"Listo {prefix}")
