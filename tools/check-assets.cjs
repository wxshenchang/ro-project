const {grfNames}=require('../upstream/app/electron/ui-skin');
const {detectClient}=require('../upstream/app/electron/client-detect');
const fs=require('node:fs'), path=require('node:path');
function validate(dir){
  const files=fs.readdirSync(dir);
  const all=new Set(), paths={}, cache=new Map();
  for(const [key,base] of Object.entries({data_grf:'data.grf',rdata_grf:'rdata.grf',official_grf:'official_data.grf'})){
    const found=files.filter(f=>f.toLowerCase()===base);
    if(found.length>1) throw new Error('文件名大小写冲突 '+base);
    if(!found.length){
      if(key==='data_grf') throw new Error('缺少 data.grf。请提供有权使用的资源目录。');
      continue;
    }
    const file=path.resolve(dir,found[0]), names=grfNames(file);
    if(!names.length) throw new Error('无法读取资源索引 '+base);
    cache.set(file,names);paths[key]=file;
    for(const name of names) all.add(name.toLowerCase().split(/[\\/]/).pop());
  }
  for(const name of ['iz_int','int_land','izlude','prontera']){
    for(const ext of ['rsw','gat','gnd']){
      if(!all.has(name+'.'+ext)) throw new Error('缺少起始地图文件 '+name+'.'+ext);
    }
  }
  const result=detectClient(paths,f=>cache.get(f));
  console.log('区域',result.client||'未识别','已确认基础地图索引，仍需进游戏验证资源完整性。');
}
if(require.main===module){
  try {validate(process.argv[2]||'runtime/assets');}
  catch(e){console.error(e.message);process.exitCode=1;}
}
module.exports={validate};
