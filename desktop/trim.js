// Leaves out graphics files the app never uses, to keep the download smaller.
const fs = require('fs'), path = require('path');
exports.default = async c => { for (const f of ['dxcompiler.dll', 'dxil.dll', 'LICENSES.chromium.html.br']) fs.rmSync(path.join(c.appOutDir, f), { force: true }); };
