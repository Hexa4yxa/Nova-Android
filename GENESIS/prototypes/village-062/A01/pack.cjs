// Make one offline copy; the development files stay individually editable.
const fs=require('node:fs');
let src=fs.readFileSync('scene.js','utf8');
for(const id of ['terrain','atlas']){
 const file=id+'.webp';
 src=src.replace("'"+file+"'","'data:image/webp;base64,"+fs.readFileSync(file).toString('base64')+"'");
}
const html=fs.readFileSync('index.html','utf8').replace('<script src="scene.js"></script>',()=>'<script>'+src+'</script>');
fs.writeFileSync(process.argv[2]||'GENESIS-A01.html',html,{flag:'wx'});
