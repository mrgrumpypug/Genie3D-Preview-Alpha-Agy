import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';

const compile = path => ts.transpileModule(readFileSync(new URL(path, import.meta.url), 'utf8'), {
  compilerOptions: {module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX},
}).outputText;
const sorting = {};
vm.runInNewContext(compile('../src/components/libraryView.ts'), {exports: sorting});

test('both library item types use immutable four-way sorting and selection follows displayed order', () => {
  const items = [{id:'z',name:'Zebra',modifiedAt:2},{id:'a',name:'Alpha',modifiedAt:3},{id:'b',name:'beta',modifiedAt:1}];
  for (const [sort, order] of [['recent','azb'],['oldest','bza'],['name-asc','abz'],['name-desc','zba']]) {
    assert.equal(sorting.sortLibraryItems(items,sort).map(item=>item.id).join(''),order);
  }
  assert.equal(items.map(item=>item.id).join(''),'zab');
  const selection = {};
  vm.runInNewContext(compile('../src/components/mediaLibraryInteractions.ts'), {exports: selection});
  const order = sorting.sortLibraryItems(items,'name-asc').map(item=>item.id);
  assert.deepEqual([...selection.nextMediaSelection(order,['a'],'z','a',{range:true,toggle:false}).selectedIds],['a','b','z']);
  assert.deepEqual([...selection.mediaDragIds(order,['z','a'],'z')],['a','z']);
});

function components() {
  let position = null;
  let expandedRegistrations = 0;
  const effects = [], refs = [], listeners = new Map();
  const jsx = (type,props) => ({type,props});
  const exports = {};
  const document = {body:{},activeElement:null,addEventListener(){},removeEventListener(){}};
  vm.runInNewContext(compile('../src/components/Shell/LibraryBrowserControls.tsx'), {exports,document,getComputedStyle:element=>({visibility:element.visibility??'visible'}),
    window:{innerHeight:800,innerWidth:1000,addEventListener:(name,fn)=>listeners.set(name,fn),removeEventListener:name=>listeners.delete(name)},
    require: name => name === 'react' ? {
      useState:()=>[position,value=>{position=value;}],useRef:()=>{const ref={current:{getBoundingClientRect:()=>({bottom:100,right:200}),focus(){}}};refs.push(ref);return ref;},useEffect:fn=>effects.push(fn),
    } : name.includes('useExpandedView') ? {useExpandedView(){expandedRegistrations++;}} : name === 'react/jsx-runtime' ? {jsx,jsxs:jsx} : name === 'react-dom' ? {createPortal:child=>child} : name.includes('libraryView') ? sorting : {ExpandViewIcon:'expand-icon'},
  });
  const nodes = tree => {
    const result=[];
    function visit(node) {if(Array.isArray(node))return node.forEach(visit);if(!node||typeof node!=='object')return;result.push(node);visit(node.props?.children);}
    visit(tree);return result;
  };
  return {exports,nodes,effects,document,listeners, expandedRegistrations: () => expandedRegistrations};
}

test('media and projects expose identical sort/list/grid/expand callbacks and sort choices', () => {
  for (const label of ['Media Library','Projects']) {
    const c=components(), views=[], sorts=[];let expanded=0;
    const props={label,sort:'recent',onSort:value=>sorts.push(value),view:'grid',onView:value=>views.push(value),expanded:false,onExpand:()=>expanded++,expandRef:{current:null}};
    const buttons=c.nodes(c.exports.LibraryViewControls(props)).filter(node=>node.type==='button');
    assert.equal(buttons.length,4);
    buttons[1].props.onClick();buttons[2].props.onClick();buttons[3].props.onClick();
    assert.deepEqual(views,['list','grid']);assert.equal(expanded,1);
    buttons[0].props.onClick();
    const choices=c.nodes(c.exports.LibraryViewControls(props)).filter(node=>node.props?.role==='menuitemradio');
    assert.equal(choices.length,4);
    choices[0].props.onClick();assert.deepEqual(sorts,['name-asc']);
  }
});

test('shared expanded dialog mounts either library, closes on backdrop/Escape and restores focus', () => {
  for (const label of ['Media Library','Projects']) {
    const c=components();let closes=0,restores=0,focuses=0;
    const ref={current:{focus(){focuses++;},querySelectorAll:()=>[]}};
    const tree=c.exports.ExpandedLibraryDialog({label,onClose:()=>closes++,dialogRef:ref,returnFocusRef:{current:{focus(){restores++;}}},children:{type:'content',props:{}}});
    assert.equal(c.expandedRegistrations(), 1);
    assert.ok(c.nodes(tree).some(node=>node.props?.role==='dialog'&&node.props['aria-label']===label));
    const cleanup=c.effects[0]();assert.equal(focuses,1);
    tree.props.onPointerDown({target:{},currentTarget:{}});assert.equal(closes,0);
    const backdrop={};tree.props.onPointerDown({target:backdrop,currentTarget:backdrop});assert.equal(closes,1);
    c.listeners.get('keydown')({key:'Escape',preventDefault(){}});assert.equal(closes,2);
    cleanup();assert.equal(restores,1);assert.equal(c.listeners.size,0);
  }
});

test('expanded focus cycling skips disabled or hidden controls', () => {
  const c=components();let firstFocused=0,lastFocused=0;
  const element = (focus, extra={}) => ({focus,getClientRects:()=>[{}],matches:()=>false,closest:()=>null,...extra});
  const hidden=element(()=>assert.fail('hidden control focused'),{visibility:'hidden'});
  const disabled=element(()=>assert.fail('disabled control focused'),{matches:()=>true});
  const first=element(()=>firstFocused++),last=element(()=>lastFocused++);
  const ref={current:{focus(){},querySelectorAll:()=>[hidden,first,disabled,last]}};
  c.exports.ExpandedLibraryDialog({label:'Projects',onClose(){},dialogRef:ref,returnFocusRef:{current:null},children:null});
  const cleanup=c.effects[0]();
  c.document.activeElement=last;c.listeners.get('keydown')({key:'Tab',shiftKey:false,preventDefault(){}});
  c.document.activeElement=first;c.listeners.get('keydown')({key:'Tab',shiftKey:true,preventDefault(){}});
  assert.equal(firstFocused,1);assert.equal(lastFocused,1);cleanup();
});
