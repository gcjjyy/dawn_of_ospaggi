// Cross-check all eight OSP1 streams against their VGM event sequences.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {parse,mix} = require('../tools/vgm')

// Compare edges, not just the end state. A key or percussion retrigger
// can consist of two successive writes in the same row.
function apply(state,row){
    const changes=[]
    for(const [r,v] of row){
        if(state[r]!==v) changes.push((r<<8)|v)
        state[r]=v
    }
    return changes
}

const lengths=[4225,6913,3457,3847,4993,3841,5377,4609]
const loops=[961,769,385,775,385,769,1,769]
const rates=[64,64,60,48,60,56,60,60]
for(let id=0;id<8;++id){
    const name='ST0'+id
    const {frames,loop,rate}=mix(parse(fs.readFileSync('art/music/'+name+'.vgm')),id)
    assert.equal(frames.length,lengths[id])
    assert.equal(loop,loops[id])
    assert.equal(rate,rates[id])

    const data=fs.readFileSync('dist/'+name+'.OPL')
    assert.equal(data.toString('ascii',0,4),'OSP1')
    assert.ok(data.length<=64000)
    assert.equal(data[6],rate)
    assert.ok(data[7]<6)

    const expected=new Int16Array(256).fill(-1),actual=expected.slice()
    const repeat=data.readUInt16LE(4)
    let offset=8,irq=0,row=0,maxDelay=0
    for(let pass=0;pass<3;pass++){
        for(let i=pass?loop:0;i<frames.length;++i){
            const where=name+' row '+i+' pass '+pass
            if(i===loop) assert.equal(offset,repeat,where)
            const n=data[offset++],packed=[]
            assert.ok(offset+2*n<=data.length,where)
            for(let j=0;j<n;j++){
                const r=data[offset++],v=data[offset++]
                if(r>=0xc0 && r<=0xc8) assert.equal(v&0x30,0x30,where)
                packed.push([r,v])
            }
            assert.deepEqual(apply(actual,packed),apply(expected,frames[i]),where)
            // The initial patch is synchronous. The rest has a fixed budget
            // of 12 port writes per IRQ. Check that bursts don't pile up.
            if(row){
                const arrival=Math.ceil(row*37287/(rate*133))
                irq=Math.max(arrival,irq)
                maxDelay=Math.max(maxDelay,irq-arrival)
                irq+=Math.max(1,Math.ceil(n/12))
            }
            ++row
        }
        assert.equal(offset,data.length)
        offset=repeat
    }
    assert.ok(maxDelay<=4,name+' sustained IRQ backlog')
    console.log(name,rate+' Hz, two repeats OK, peak jitter',maxDelay,'PIT ticks')
}
