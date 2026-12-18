from pathlib import Path
import base64, json, gzip

web = Path("web")
html = (
    (web / "index.html")
    .read_text()
    .replace('<option value="custom">Custom solver</option>', "")
    .replace(
        '<script src="app.js">',
        '<script src="assets.js"></script><script src="app.js">',
    )
)
(web / "OPEN.html").write_text(html)
with (web / "assets.js").open("w") as f:
    f.write("const assetBank={\n")
    for path in sorted(web.iterdir()):
        if path.suffix not in (".bin", ".glb", ".json") or path.name.startswith(
            ("check", "fine", "run")
        ):
            continue
        raw = path.read_bytes()
        if path.suffix == ".glb":
            for i in range(0, len(raw), 3000000):
                f.write(
                    json.dumps("part" + str(i // 3000000))
                    + ':"'
                    + base64.b64encode(raw[i : i + 3000000]).decode()
                    + '",\n'
                )
        else:
            f.write(
                json.dumps(path.name)
                + ':"'
                + base64.b64encode(gzip.compress(raw, 3)).decode()
                + '",\n'
            )
    f.write("""};
const originalFetch=window.fetch.bind(window)
const decode=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let j=0;j<u.length;j++)u[j]=b.charCodeAt(j);return u}
window.fetch=async input=>{
const key=(input.url||String(input)).split('/').pop()
if(key==='campus.glb'){
 const parts=[]
 for(let j=0;assetBank['part'+j];j++){parts.push(decode(assetBank['part'+j]));delete assetBank['part'+j]}
 return new Response(new Blob(parts),{headers:{'Content-Length':String(parts.reduce((t,u)=>t+u.length,0))}})
}
if(key in assetBank)return new Response(new Blob([decode(assetBank[key])]).stream().pipeThrough(new DecompressionStream('gzip')))
return originalFetch(input)
}
""")
