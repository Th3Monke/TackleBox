set -e; cd "$(dirname "$0")"
node -e '
const fs=require("fs"),r=f=>fs.readFileSync(f,"utf8"),b=f=>fs.readFileSync("node_modules/@fontsource/"+f).toString("base64");
let css=r("ui/app.css").replace("@@TINY@@",()=>b("silkscreen/files/silkscreen-latin-400-normal.woff2")).replace("@@PIXEL@@",()=>b("jersey-10/files/jersey-10-latin-400-normal.woff2")).replace("@@BODY4@@",()=>b("chakra-petch/files/chakra-petch-latin-400-normal.woff2")).replace("@@BODY6@@",()=>b("chakra-petch/files/chakra-petch-latin-600-normal.woff2"));
const QR=fs.readFileSync("node_modules/qrcode-generator/dist/qrcode.js","utf8").replace(/^\/\/# source.*$/m,"");fs.writeFileSync("ui/qr.js",QR);
const js=["proto","zip","md5","theme","main","more","qr","two1","control","make","boot"].map(f=>r("ui/"+f+".js")).join("\n");
fs.writeFileSync("go/index.html","<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Tacklebox</title><link rel=\"icon\" href=\"data:image/png;base64,"+(fs.existsSync("go/icon.png")?fs.readFileSync("go/icon.png").toString("base64"):"")+"\"><style>"+css+"</style></head><body>"+r("ui/body.html")+"<script>/*TOKEN*/</script><script>"+js+"</script></body></html>");
fs.mkdirSync("docs",{recursive:true});fs.copyFileSync("go/index.html","docs/app.html");fs.copyFileSync("ui/theme.js","docs/theme.js");
'
