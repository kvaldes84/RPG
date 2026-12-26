import * as THREE from 'three';
import {createMyriam} from './character.js';
import {OutlineEffect} from 'three/addons/effects/OutlineEffect.js';

const viewport=document.getElementById('viewport');
const loading=document.getElementById('loading');
const label=document.getElementById('view-label');
const scene=new THREE.Scene();
scene.background=new THREE.Color(0x241c23);
scene.fog=new THREE.Fog(0x241c23,5.5,11);
const camera=new THREE.PerspectiveCamera(32,1,.1,40);
const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});
const outlineEffect = new OutlineEffect(renderer);
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.12;
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);

scene.add(new THREE.HemisphereLight(0xffe8d5,0x392832,2.05));
const key=new THREE.DirectionalLight(0xffe0bd,3.3);key.position.set(-3.5,5,4);key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-2;key.shadow.camera.right=2;key.shadow.camera.top=3;key.shadow.camera.bottom=-1;scene.add(key);
const fill=new THREE.DirectionalLight(0xc4d4ff,1.25);fill.position.set(3,2,2);scene.add(fill);
const rim=new THREE.DirectionalLight(0xffb45f,2.2);rim.position.set(1.5,3,-3);scene.add(rim);
const floorMat=new THREE.MeshStandardMaterial({color:0x332831,roughness:.92});
const floor=new THREE.Mesh(new THREE.CircleGeometry(2.3,64),floorMat);floor.rotation.x=-Math.PI/2;floor.position.y=-.012;floor.receiveShadow=true;scene.add(floor);
const grid=new THREE.GridHelper(4.6,23,0x78606a,0x4c3c45);grid.position.y=-.006;grid.material.transparent=true;grid.material.opacity=.25;scene.add(grid);
const stageRing=new THREE.Mesh(new THREE.TorusGeometry(.78,.006,8,96),new THREE.MeshBasicMaterial({color:0x9d754c,transparent:true,opacity:.7}));stageRing.rotation.x=Math.PI/2;stageRing.position.y=.003;scene.add(stageRing);

const character=createMyriam();
character.scale.y=.94;
scene.add(character);
const turntable=new THREE.Group();turntable.name='Character turntable';scene.add(turntable);scene.remove(character);turntable.add(character);
const target=new THREE.Vector3(0,.84,0);
let radius=4.25,theta=0,phi=Math.PI/2.04;
const minRadius=2.7,maxRadius=6.8;
let dragging=false,lastX=0,lastY=0,wire=false,altLight=false;
function updateCamera(){phi=THREE.MathUtils.clamp(phi,.25,Math.PI-.25);camera.position.set(target.x+radius*Math.sin(phi)*Math.sin(theta),target.y+radius*Math.cos(phi),target.z+radius*Math.sin(phi)*Math.cos(theta));camera.lookAt(target);}
updateCamera();

function resize(){const w=viewport.clientWidth,h=viewport.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/Math.max(h,1);camera.updateProjectionMatrix();}
new ResizeObserver(resize).observe(viewport);resize();
renderer.domElement.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;lastY=e.clientY;renderer.domElement.setPointerCapture(e.pointerId);renderer.domElement.style.cursor='grabbing';});
renderer.domElement.addEventListener('pointermove',e=>{if(!dragging)return;const dx=e.clientX-lastX,dy=e.clientY-lastY;lastX=e.clientX;lastY=e.clientY;theta-=dx*.008;phi-=dy*.006;updateCamera();});
function stopDrag(e){dragging=false;renderer.domElement.style.cursor='grab';}
renderer.domElement.addEventListener('pointerup',stopDrag);renderer.domElement.addEventListener('pointercancel',stopDrag);
renderer.domElement.addEventListener('wheel',e=>{e.preventDefault();radius=THREE.MathUtils.clamp(radius+e.deltaY*.003,minRadius,maxRadius);updateCamera();},{passive:false});
renderer.domElement.style.cursor='grab';

function setView(v){const views={front:[0,Math.PI/2.04,'FRONT VIEW'],side:[Math.PI/2,Math.PI/2.04,'RIGHT SIDE'],back:[Math.PI,Math.PI/2.04,'BACK VIEW'],threeq:[-.58,Math.PI/2.04,'¾ FRONT VIEW']};const a=views[v];if(!a)return;theta=a[0];phi=a[1];label.textContent=a[2];updateCamera();document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('active',b.dataset.view===v));}
document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>setView(b.dataset.view)));
document.querySelectorAll('[data-part]').forEach(input=>input.addEventListener('change',()=>{const group=character.userData.parts[input.dataset.part];if(group)group.visible=input.checked;}));
document.getElementById('wire-btn').addEventListener('click',e=>{wire=!wire;e.currentTarget.setAttribute('aria-pressed',String(wire));character.traverse(o=>{if(o.isMesh&&o.material){const mats=Array.isArray(o.material)?o.material:[o.material];mats.forEach(m=>{if(m.userData.baseWire===undefined)m.userData.baseWire=m.wireframe;m.wireframe=wire;});}});});
document.getElementById('light-btn').addEventListener('click',e=>{altLight=!altLight;e.currentTarget.setAttribute('aria-pressed',String(altLight));key.intensity=altLight?1.45:3.3;fill.intensity=altLight?2.3:1.25;rim.intensity=altLight?1.0:2.2;});
document.getElementById('reset-btn').addEventListener('click',()=>{radius=4.25;turntable.rotation.y=0;setView('front');});
const clock=new THREE.Clock();
function render(){requestAnimationFrame(render);const dt=Math.min(clock.getDelta(),.05);outlineEffect.render(scene,camera);}
render();
loading.classList.add('hidden');
setTimeout(()=>loading.remove(),500);
setView('front');
window.addEventListener('keydown',e=>{if(e.key==='1')setView('front');if(e.key==='2')setView('side');if(e.key==='3')setView('back');if(e.key==='0')document.getElementById('reset-btn').click();});
