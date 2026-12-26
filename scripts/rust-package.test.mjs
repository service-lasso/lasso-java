import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdtemp,mkdir,writeFile,readFile,symlink,lstat,rm,open} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {materializeRustPayload,packageRustJava} from './package-rust.mjs';
import {verifyVariantChecksum} from './package.mjs';
const mapping=JSON.parse(await readFile(new URL('./rust-legal-map.json',import.meta.url),'utf8'));
const linux={skip:process.platform!=='linux'};
async function fixture(root){
 const source=path.join(root,'source');await mkdir(path.join(source,'bin'),{recursive:true});await writeFile(path.join(source,'bin/java'),'fixture',{mode:0o755});await mkdir(path.join(source,'legal/java.base'),{recursive:true});
 for(const name of ['ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO','LICENSE','cldr.md'])await writeFile(path.join(source,'legal/java.base',name),'exact license '+name+'\n');
 for(const [name,target] of Object.entries(mapping)){await mkdir(path.dirname(path.join(source,name)),{recursive:true});await symlink(target,path.join(source,name));}
 return source;
}
test('all audited legal aliases become independent ordinary files with identical bytes',linux,async()=>{
 const root=await mkdtemp(path.join(os.tmpdir(),'java-rust-copy-'));try{const source=await fixture(root),out=path.join(root,'output');const result=await materializeRustPayload(source,out);assert.equal(result.materializedLicenses,148);
  for(const name of Object.keys(mapping)){const input=path.join(source,name),output=path.join(out,name);assert.ok((await lstat(input)).isSymbolicLink());const stat=await lstat(output);assert.ok(stat.isFile()&&!stat.isSymbolicLink());assert.equal(stat.nlink,1);assert.deepEqual(await readFile(output),await readFile(input));}
 }finally{await rm(root,{recursive:true,force:true});}
});
test('unlisted, changed, broken, indirect and missing license aliases refuse before output',linux,async t=>{
 for(const kind of ['unlisted','changed','broken','indirect','missing'])await t.test(kind,async()=>{
  const root=await mkdtemp(path.join(os.tmpdir(),'java-rust-refuse-'));try{const source=await fixture(root),out=path.join(root,'output'),first=Object.keys(mapping)[0];
   if(kind==='unlisted')await symlink('java',path.join(source,'bin/other'));
   if(kind==='changed'){await rm(path.join(source,first));await symlink('../java.base/LICENSE',path.join(source,first));}
   if(kind==='broken')await rm(path.join(source,'legal/java.base/LICENSE'));
   if(kind==='indirect'){await rm(path.join(source,'legal/java.base/LICENSE'));await symlink('missing',path.join(source,'legal/java.base/LICENSE'));}
   if(kind==='missing')await rm(path.join(source,first));
   await assert.rejects(()=>materializeRustPayload(source,out));await assert.rejects(()=>lstat(out),{code:'ENOENT'});
  }finally{await rm(root,{recursive:true,force:true});}
 });
});
test('budget, portable alias and existing output refuse',linux,async()=>{
 const root=await mkdtemp(path.join(os.tmpdir(),'java-rust-limit-'));try{const source=await fixture(root),out=path.join(root,'output');await mkdir(out);await writeFile(path.join(out,'foreign'),'kept');await assert.rejects(()=>materializeRustPayload(source,out));assert.equal(await readFile(path.join(out,'foreign'),'utf8'),'kept');
  await assert.rejects(()=>materializeRustPayload(source,path.join(source,'nested')));
  await writeFile(path.join(source,'A'),'a');await writeFile(path.join(source,'a'),'b');await assert.rejects(()=>materializeRustPayload(source,path.join(root,'collision')));await rm(path.join(source,'A'));await rm(path.join(source,'a'));
  const huge=await open(path.join(source,'huge'),'wx');await huge.truncate(1024*1024*1024);await huge.close();await assert.rejects(()=>materializeRustPayload(source,path.join(root,'huge')),/budget/);
 }finally{await rm(root,{recursive:true,force:true});}
});
test('variant checksum authority is exact and cached corrupt bytes refuse',()=>{
 const bytes=Buffer.from('verified fixture'),sha=createHash('sha256').update(bytes).digest('hex');assert.equal(verifyVariantChecksum(bytes,sha,'asset.tar.gz'),sha);assert.equal(verifyVariantChecksum(bytes,sha+'  asset.tar.gz\n','asset.tar.gz'),sha);
 for(const text of ['',sha+'\n'+sha,sha+' other.tar.gz','0'.repeat(64)])assert.throws(()=>verifyVariantChecksum(bytes,text,'asset.tar.gz'));
 assert.throws(()=>verifyVariantChecksum(Buffer.from('changed'),sha,'asset.tar.gz'));
});
test('variant admits only Linux x64 JRE17',async()=>{await assert.rejects(()=>packageRustJava('win32','17.0.18+8'));await assert.rejects(()=>packageRustJava('linux','21.0.10+7'));});
