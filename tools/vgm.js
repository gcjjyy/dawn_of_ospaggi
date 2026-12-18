// One YM3812. The latest Ospaggi captures use 48, 56, 60 or 64 tracker rows/s.
// Each row ends in either 0x62 or a 0x61 delay rounded to whole 44.1 kHz samples.
const fs = require('node:fs')
function parse(d) {
    const word = p => d.readUInt32LE(p)
    if(d.toString('ascii',0,4)!=='Vgm ' || word(0x50)!==3579545)
        throw Error('Expected a single 3.579545 MHz YM3812')
    const rate=word(0x24), frames=[]
    if(![48,56,60,64].includes(rate)) throw Error('Unsupported row rate')
    let row=[],loop=-1,time=0,loopTime
    for(let p=0x34+word(0x34);;){
        if(p===0x1c+word(0x1c)){
            if(row.length) throw Error('Loop splits a row')
            loop=frames.length
            loopTime=time
        }
        const c=d[p++]
        if(c===0x66) break
        if(c===0x62 || c===0x61){
            time+=c===0x62?735:d.readUInt16LE(p)
            if(c===0x61) p+=2
            frames.push(row)
            if(Math.abs(time-frames.length*44100/rate)>1) throw Error('Irregular timing')
            row=[]
        }else if(c===0x5a && p+2<=d.length) row.push([d[p++],d[p++]])
        else throw Error('Unsupported VGM command at '+(p-1))
    }
    if(row.length || time!==word(0x18) || loop<0 || loop>=frames.length ||
       time-loopTime!==word(0x20)) throw Error('Invalid VGM timing')
    return {frames,loop,rate}
}

// Lower each output 9 dB to leave headroom for percussion and sound effects.
// Keep key scaling and FM modulation indices. Only the ST07 intro uses its
// channel 5 modulator as a second output, with unattenuated total level.
const outputs = new Set([0x43,0x44,0x45,0x4b,0x4c,0x4d,0x51,0x52,0x53,0x54,0x55])
function mix({frames,loop,rate},id) {
    frames=frames.map(row=>row.map(([r,v])=>{
        if(outputs.has(r) || (id===7 && r===0x4a && v===0))
            v=(v&192)|Math.min(63,(v&63)+12)
        return [r,v]
    }))
    return {frames,loop,rate}
}

function pack({frames,loop,rate},voice){
    const state=new Map(),end=new Map()
    for(const row of frames) for(const [r,v] of row) end.set(r,v)
    const data=[],header=Buffer.alloc(8)
    header.write('OSP1')
    header[6]=rate
    header[7]=voice
    for(let i=0;i<frames.length;i++){
        if(i===loop){
            header.writeUInt16LE(header.length+data.length,4)
            // The loop's first writes must work after both the intro and the tail.
            for(const [r,v] of end) if(state.get(r)!==v) state.delete(r)
        }
        const mark=data.length
        data.push(0)
        for(const [r,v] of frames[i]){
            if(state.get(r)===v) continue
            state.set(r,v)
            data.push(r,v)
            data[mark]++
        }
        if(data[mark]>255) throw Error('Too many writes')
    }
    if(header.length+data.length>64000) throw Error('Track exceeds DOS segment')
    return Buffer.concat([header,Buffer.from(data)])
}

// Only used on the OPL2 fallback path. Prefer a doubled voice or quiet chord.
const secondary=[3,1,3,5,1,1,1,4]
if(require.main===module) for(const [i,voice] of secondary.entries()){
    const name='ST0'+i
    const song=parse(fs.readFileSync('art/music/'+name+'.vgm'))
    const bytes=pack(mix(song,i),voice)
    fs.writeFileSync('dist/'+name+'.OPL',bytes)
    console.log(name,song.rate+' Hz',song.frames.length,'rows, loop',song.loop,bytes.length,'bytes')
}
module.exports={parse,mix}
