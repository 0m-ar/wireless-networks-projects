const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const page=fs.readFileSync(process.argv[2]||'Two-Hop-Cameras.html','utf8')
const fields=Object.fromEntries([...page.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],{}]))
const ctx={document:{getElementById:id=>fields[id]}}
for(const [s,k,opts] of page.matchAll(/<select[^>]* id="(\w+)"[^>]*>(.*?)<\/select>/g)){
 const option=[...opts.matchAll(/<option([^>]*)>([^<]+)<\/option>/g)]
 const d=option.find(m=>m[1].includes('selected'))||option[0]
 fields[k].value=(d[1].match(/value="([^"]*)"/)||[])[1]||d[2]
}
vm.runInNewContext(page.split('<script>')[1].split('</script>')[0],ctx)
assert(fields.mainRows.innerHTML.includes('101.23'))
let total=0
for(const n of [4,8,16,24])for(const l of [0,50,100])for(const t of ['before','during','after'])for(const m of ['common','path'])for(const focus of ['shared5','wired','dual24'])for(const p of ['calibrated','adaptive','goodput-following']){
 for(const [k,z] of Object.entries({n,l,t,m,focus,p})) fields[k].value=String(z)
 fields.n.onchange()
 for (const [k,expected] of Object.entries({mainRows:3,polRows:3,sens:10})){
 const s=fields[k].innerHTML
 assert.equal(s.split('<tr>').length-1,expected)
 assert(!/NaN|undefined|Infinity/.test(s))
 }
 assert.equal(Boolean(fields.ci.innerHTML),t=='during')
 total++
}
fields.reset.onclick()
assert(fields.mainRows.innerHTML.includes('39.92'))
console.log(total,'settings and reset verified')
