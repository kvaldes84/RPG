import * as THREE from 'three';

const C = {
  skin: 0xf3d9c8, skinShadow: 0xd6a994, hair: 0xa82a1e, hairDark: 0x6e1e1a,
  hairGold: 0xe8a83a, eye: 0xe39a2d, horn: 0x7a1f22, hornTip: 0xc68b48,
  crimson: 0xb3261e, deep: 0x8e1b17, cream: 0xf4e6cf, gold: 0xe8a83a,
  orange: 0xc4581f, leather: 0x8b5a2b, boot: 0x5a3420, copper: 0xc97b4a,
  outline: 0x3b1a14, shadow: 0x6e1e1a
};
const toonRampData = new Uint8Array([48,48,48,255, 112,112,112,255, 188,188,188,255, 255,255,255,255]);\nconst toonRamp = new THREE.DataTexture(toonRampData,4,1,THREE.RGBAFormat);\ntoonRamp.magFilter=THREE.NearestFilter;toonRamp.minFilter=THREE.NearestFilter;toonRamp.generateMipmaps=false;toonRamp.needsUpdate=true;\nconst mat = (color, roughness=.78, extra={}) => new THREE.MeshToonMaterial({color, gradientMap:toonRamp, ...extra});\nconst metalMat = (color,roughness=.32,metalness=.65)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
const M = {
  skin:mat(C.skin), skinShade:mat(C.skinShadow), hair:mat(C.hair,.62), hairDark:mat(C.hairDark,.7),
  hairGold:mat(C.hairGold,.6), horn:mat(C.horn,.34), hornTip:mat(C.hornTip,.38),
  red:mat(C.crimson), deep:mat(C.deep), cream:mat(C.cream), gold:metalMat(C.gold,.32,.62),
  orange:mat(C.orange,.58), leather:mat(C.leather,.72), boot:mat(C.boot,.65),
  copper:metalMat(C.copper,.28,.72), steel:metalMat(0x9f9b96,.22,.82),
  eyeWhite:mat(0xfff4e5,.5), iris:mat(C.eye,.4), pupil:mat(0x3b1a14,.4),
  blush:mat(0xd9907d,.9), mouth:mat(0x6b3029,.7), rose:mat(0xd99a9a,.3),
  outline:mat(C.outline), black:mat(0x3b1a14)
};
function mesh(g,m,name,parent){const o=new THREE.Mesh(g,m);o.name=name;o.castShadow=true;o.receiveShadow=true;parent.add(o);return o;}
function sphere(parent,name,pos,scale,material,seg=24){const o=mesh(new THREE.SphereGeometry(1,seg,Math.max(12,Math.floor(seg*.7))),material,name,parent);o.position.set(...pos);o.scale.set(...scale);return o;}
function capsule(parent,name,a,b,r,material,r2=r){const A=new THREE.Vector3(...a),B=new THREE.Vector3(...b),d=B.clone().sub(A);const g=new THREE.CapsuleGeometry(r,Math.max(.001,d.length()-r-r2),5,12);const o=mesh(g,material,name,parent);o.position.copy(A.add(B).multiplyScalar(.5));o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());return o;}
function tube(parent,name,points,r,material,radial=9){const curve=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)));return mesh(new THREE.TubeGeometry(curve,32,r,radial,false),material,name,parent);}
function box(parent,name,pos,size,material,rot=[0,0,0],bevel=.018){const g=new THREE.BoxGeometry(...size);const o=mesh(g,material,name,parent);o.position.set(...pos);o.rotation.set(...rot);return o;}
function coneBetween(parent,name,a,b,r1,r2,material){const A=new THREE.Vector3(...a),B=new THREE.Vector3(...b),d=B.clone().sub(A);const o=mesh(new THREE.CylinderGeometry(r2,r1,d.length(),12),material,name,parent);o.position.copy(A.add(B).multiplyScalar(.5));o.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());return o;}
function torus(parent,name,pos,r,t,material,rot=[Math.PI/2,0,0]){const o=mesh(new THREE.TorusGeometry(r,t,8,32),material,name,parent);o.position.set(...pos);o.rotation.set(...rot);return o;}
function makeCrest(parent,pos,scale=.045){const g=new THREE.Group();g.name='Venus academy crest';g.position.set(...pos);g.scale.setScalar(scale);parent.add(g);torus(g,'Crest ring',[0,0,0],.72,.09,M.gold);const stem=box(g,'Venus stem',[0,-.3,.01],[.12,.95,.1],M.gold);box(g,'Venus crossbar',[0,-.35,.01],[.68,.12,.1],M.gold);return g;}
function dagger(parent,x,z){const g=new THREE.Group();g.name=x<0?'Left sheathed dagger':'Right sheathed dagger';g.position.set(x,.83,z);g.rotation.z=x<0?-.12:.12;parent.add(g);
  const sheath=mesh(new THREE.CapsuleGeometry(.027,.23,4,8),M.leather,'Dagger sheath',g);sheath.rotation.z=Math.PI/2;sheath.position.set(0,-.03,0);
  box(g,'Sheath gold throat',[0,.11,0],[.075,.035,.07],M.gold);
  const handle=mesh(new THREE.CylinderGeometry(.018,.022,.13,10),M.red,'Wrapped grip',g);handle.position.y=.19;
  sphere(g,'Dove wing pommel',[0,.27,0],[.035,.045,.025],M.gold,12);
  const guard=mesh(new THREE.TorusGeometry(.045,.009,7,18),M.gold,'Scallop guard',g);guard.position.y=.12;guard.rotation.x=Math.PI/2;
  const bladeShape=new THREE.Shape();bladeShape.moveTo(-.018,0);bladeShape.quadraticCurveTo(-.06,.09,-.035,.23);bladeShape.quadraticCurveTo(0,.3,.038,.23);bladeShape.quadraticCurveTo(.055,.11,.018,0);bladeShape.lineTo(-.018,0);\n  const blade=mesh(new THREE.ShapeGeometry(bladeShape),M.copper,'Copper steel leaf blade',g);blade.position.set(0,.26,.006);blade.scale.set(.75,1,.7);
  g.userData.weaponParts=[sheath,handle,blade,guard];return g;
}
function createMyriam(){
 const root=new THREE.Group();root.name='MYRIAM SHELTEAR / ROOT';
 const rig=new THREE.Group();rig.name='Character rig root';root.add(rig);
 const body=new THREE.Group();body.name='Body / proportions';rig.add(body);
 const hairGroup=new THREE.Group();hairGroup.name='Hair and horns';rig.add(hairGroup);
 const outfit=new THREE.Group();outfit.name='Academy uniform';rig.add(outfit);
 const armor=new THREE.Group();armor.name='Armor and bracers';rig.add(armor);
 const weapons=new THREE.Group();weapons.name='Weapons';rig.add(weapons);
 const tailGroup=new THREE.Group();tailGroup.name='Demon tail';rig.add(tailGroup);
 const scarf=new THREE.Group();scarf.name='Waist scarf';rig.add(scarf);

 // A named pivot hierarchy is deliberately retained for later skeletal/animation replacement.
 const hips=new THREE.Group();hips.name='Hips_Pivot';hips.position.y=.78;body.add(hips);
 const torsoPivot=new THREE.Group();torsoPivot.name='Spine_Pivot';torsoPivot.position.y=.78;body.add(torsoPivot);
 const headPivot=new THREE.Group();headPivot.name='Head_Pivot';headPivot.position.y=1.39;body.add(headPivot);
 const armL=new THREE.Group();armL.name='Left_Arm_Pivot';armL.position.set(-.17,1.12,0);body.add(armL);
 const armR=new THREE.Group();armR.name='Right_Arm_Pivot';armR.position.set(.17,1.12,0);body.add(armR);
 const legL=new THREE.Group();legL.name='Left_Leg_Pivot';legL.position.set(-.095,.76,0);body.add(legL);
 const legR=new THREE.Group();legR.name='Right_Leg_Pivot';legR.position.set(.095,.76,0);body.add(legR);

 // Body proportions: 1.57m overall, intentionally lean and agile.
 sphere(body,'Pelvis anatomy',[0,.78,0],[.145,.105,.09],M.skin);
 sphere(torsoPivot,'Upper torso anatomy',[0,.98,0],[.145,.205,.095],M.skin);
 capsule(body,'Neck',[0,1.16,0],[0,1.28,0],.047,M.skin);
 // Long athletic legs
 capsule(legL,'Left thigh',[-.005,-.01,0],[-.012,-.39,0],.066,M.skin);
 capsule(legL,'Left calf',[-.012,-.37,0],[-.018,-.66,.005],.047,M.skin);
 capsule(legR,'Right thigh',[.005,-.01,0],[.012,-.39,0],.066,M.skin);
 capsule(legR,'Right calf',[.012,-.37,0],[.018,-.66,.005],.047,M.skin);
 // Boots and soles
 for(const [x,p] of [[-.11,legL],[.11,legR]]){sphere(p,'Dark leather ankle boot',[x,.02,.045],[.063,.09,.105],M.boot);box(p,'Boot sole',[x,-.045,.055],[.13,.025,.21],M.black);box(p,'Boot gold buckle',[x,.065,.12],[.045,.025,.018],M.gold);}

 // Arms angled gently outward; hands remain separated from thighs.
 capsule(armL,'Upper arm',[-.01,-.01,0],[-.13,-.18,0],.043,M.skin);
 capsule(armL,'Forearm',[-.13,-.18,0],[-.22,-.34,.015],.033,M.skin);
 sphere(armL,'Left hand',[-.235,-.37,.025],[.035,.055,.025],M.skin);
 capsule(armR,'Upper arm',[.01,-.01,0],[.13,-.18,0],.043,M.skin);
 capsule(armR,'Forearm',[.13,-.18,0],[.22,-.34,.015],.033,M.skin);
 sphere(armR,'Right hand',[.235,-.37,.025],[.035,.055,.025],M.skin);
 // Fingers, simplified but individually readable.
 for(let i=0;i<4;i++){const off=(i-1.5)*.014;capsule(armR,'Right relaxed finger',[.235+off,-.39,.03],[.235+off,-.435,.032],.006,M.skin, .005);capsule(armL,'Left relaxed finger',[-.235+off,-.39,.03],[-.235+off,-.435,.032],.006,M.skin,.005);}

 // Face and head
 sphere(headPivot,'Face',[0,.045,.005],[.105,.137,.096],M.skin,32);
 sphere(headPivot,'Jaw',[0,-.035,.018],[.084,.075,.079],M.skin,24);
 sphere(headPivot,'Left ear',[-.108,.035,0],[.025,.045,.023],M.skin);
 sphere(headPivot,'Right ear',[.108,.035,0],[.025,.045,.023],M.skin);
 // Eye whites, iris, slit pupils and highlights
 for(const s of [-1,1]){
  const eye=sphere(headPivot,s<0?'Left eye':'Right eye',[s*.045,.065,.087],[.034,.023,.014],M.eyeWhite,20);
  eye.rotation.z=s*.12;
  sphere(headPivot,'Amber iris',[s*.045,.064,.101],[.014,.018,.008],M.iris,18);
  box(headPivot,'Vertical slit pupil',[s*.045,.064,.109],[.004,.019,.004],M.pupil);
  sphere(headPivot,'Eye highlight',[s*.039,.072,.11],[.005,.005,.003],M.eyeWhite,10);
  tube(headPivot,'Upper eyelid',[[s*.078,.071,.086],[s*.05,.09,.095],[s*.018,.088,.095]],.004,M.hairDark,6);
  tube(headPivot,'Eyebrow',[[s*.075,.112,.085],[s*.045,.123,.09],[s*.018,.117,.09]],.004,M.hairDark,6);
 }
 // Raised left brow, smirk and fang
 tube(headPivot,'Smirk',[[-.025,-.005,.096],[.012,-.012,.102],[.046,.002,.096]],.0035,M.mouth,6);
 sphere(headPivot,'Small fang',[.035,-.004,.101],[.006,.012,.004],M.cream,10);
 sphere(headPivot,'Beauty mark',[-.075,.026,.091],[.004,.004,.002],M.hairDark,8);
 for(let i=0;i<5;i++)sphere(headPivot,'Nose freckles',[-.025+i*.012,.018,.098],[.0025,.0025,.0015],M.skinShade,8);
 sphere(headPivot,'Nose',[0,.027,.095],[.012,.009,.008],M.skinShade,12);
 // Hair cap and layered bob
 sphere(hairGroup,'Hair cap',[0,1.46,-.005],[.116,.115,.105],M.hair,28);
 sphere(hairGroup,'Back hair',[0,1.385,-.035],[.115,.13,.105],M.hair,24);
 for(const s of [-1,1]){
  capsule(hairGroup,'Layered face framing lock',[s*.082,1.46,.045],[s*.095,1.31,.055],.022,M.hair);
  tube(hairGroup,'Flame flick lock',[[s*.09,1.34,.05],[s*.11,1.31,.055],[s*.13,1.33,.045]],.014,M.hairGold,8);
 }
 // Swept side fringe and crown ahoge
 tube(hairGroup,'Side swept fringe',[[-.1,1.51,.04],[-.065,1.55,.09],[0,1.52,.103],[.065,1.48,.08]],.025,M.hair,10);
 tube(hairGroup,'Ahoge',[[.005,1.56,0],[.025,1.61,.005],[.06,1.6,.005]],.009,M.hair,8);
 // High short ponytail
 const pony=new THREE.Group();pony.name='Ponytail_Pivot';pony.position.set(.025,1.53,-.075);hairGroup.add(pony);
 sphere(pony,'Ponytail tie',[0,0,0],[.035,.025,.03],M.gold,12);
 tube(pony,'Ponytail main',[[0,0,0],[.015,-.055,-.025],[.045,-.105,-.02],[.075,-.13,.005]],.035,M.hair,10);
 tube(pony,'Ponytail gold tips',[[.075,-.13,.005],[.09,-.16,.012],[.12,-.17,.018]],.027,M.hairGold,9);
 // Horns swept back
 for(const s of [-1,1]){
  tube(hairGroup,'Swept garnet horn',[[s*.07,1.53,-.005],[s*.105,1.57,-.035],[s*.12,1.59,-.085]],.018,M.horn,10);
  coneBetween(hairGroup,'Horn gold tip',[s*.12,1.59,-.085],[s*.13,1.605,-.112],.018,.001,M.hornTip);
 }
 // Dove hair ornament
 sphere(hairGroup,'Dove hair clip',[.055,1.515,-.08],[.025,.012,.01],M.gold,12);

 // Uniform bodysuit and tunic
 sphere(outfit,'Cream high-neck bodysuit torso',[0,1.0,0],[.151,.205,.101],M.cream,24);
 capsule(outfit,'Cream high collar',[0,1.17,0],[0,1.205,0],.049,M.cream);
 sphere(outfit,'Crimson cropped tunic',[0,1.035,.003],[.16,.145,.105],M.red,24);
 // V neckline trim
 tube(outfit,'Gold V neckline',[[-.075,1.14,.083],[0,1.07,.111],[.075,1.14,.083]],.006,M.gold,8);
 box(outfit,'Tunic gold hem',[0,.885,.003],[.31,.018,.2],M.gold);
 sphere(outfit,'Scallop chest clasp',[0,1.13,.113],[.022,.018,.009],M.gold,14);
 // back crest is oriented toward -Z
 const crest=makeCrest(outfit,[0,1.025,-.108],.033);crest.rotation.y=Math.PI;
 // Belt and buckle
 const belt=mesh(new THREE.CylinderGeometry(.151,.151,.075,32,1,true),M.leather,'Wide low hip belt',outfit);belt.position.y=.82;belt.scale.z=.72;
 box(outfit,'Gold scallop buckle',[0,.82,.11],[.065,.055,.018],M.gold);
 // Left hip pouch
 box(outfit,'Left hip pouch',[-.17,.79,.01],[.075,.09,.07],M.leather,[0,0,-.1]);
 box(outfit,'Pouch clasp',[-.17,.82,.05],[.025,.018,.012],M.gold);
 // Pleated short wrap skirt
 for(let i=0;i<9;i++){const a=(i/9)*Math.PI*2;const x=Math.sin(a)*.135,z=Math.cos(a)*.08;const pleat=box(outfit,'Crimson skirt pleat',[x,.72,z],[.095,.16,.035],i%2?M.deep:M.red,[0,a,0]);}
 // gold hem front curve
 tube(outfit,'Skirt gold hem',[[-.13,.64,.055],[-.07,.62,.09],[0,.625,.1],[.07,.62,.09],[.13,.64,.055]],.005,M.gold,7);
 // Stockings with crimson bands
 for(const s of [-1,1]){
  capsule(outfit,'Cream thigh high stocking',[s*.105,.53,0],[s*.11,.22,0],.055,M.cream);
  torus(outfit,'Crimson stocking top',[s*.105,.55,0],.054,.009,M.red);
 }
 // Right shoulder pauldron and Venus engraving
 sphere(armor,'Right leather pauldron',[.19,1.12,0],[.105,.075,.105],M.orange,20);
 tube(armor,'Pauldron gold edging',[[.11,1.14,.04],[.17,1.18,.075],[.25,1.13,.04]],.006,M.gold,8);
 makeCrest(armor,[.19,1.12,.097],.028);
 // Forearm bracers
 for(const s of [-1,1]){
  const parent=s<0?armL:armR;
  capsule(armor,'Burnt orange forearm bracer',[s*.13, .94, .01],[s*.22,.78,.025],.043,M.orange);
  sphere(armor,'Gold rose bracer motif',[s*.22,.83,.063],[.016,.018,.008],M.gold,12);
 }
 // Ankle boot gold wing details
 for(const s of [-1,1]){tube(armor,'Boot wing detail',[[s*.11,.09,.14],[s*.13,.12,.16],[s*.15,.1,.14]],.006,M.gold,6);}
 // Paired daggers sheathed at hips
 dagger(weapons,-.19,.035);dagger(weapons,.19,.035);

 // Slim demon tail, articulated-looking curved segments and heart-spade tip
 tube(tailGroup,'Demon tail',[[0,.78,-.08],[-.04,.7,-.16],[-.1,.62,-.22],[-.12,.5,-.24],[-.08,.43,-.23]],.018,M.horn,10);
 const heart=new THREE.Shape();heart.moveTo(0,-.025);heart.bezierCurveTo(-.055,.015,-.06,.075,0,.075);heart.bezierCurveTo(.06,.075,.055,.015,0,-.025);
 const heartMesh=mesh(new THREE.ShapeGeometry(heart),M.horn,'Heart spade tail tip',tailGroup);heartMesh.position.set(-.08,.42,-.23);heartMesh.scale.set(.48,.48,.48);heartMesh.rotation.z=-.35;
 // Gold scarf tied at rear waist; two soft tapered tails
 sphere(scarf,'Scarf knot',[0,.79,-.09],[.06,.045,.035],M.gold,14);
 for(const s of [-1,1]){
  tube(scarf,'Orange gold scarf tail',[[s*.025,.79,-.1],[s*.05,.67,-.13],[s*.06,.52,-.14],[s*.04,.39,-.15]],.022,M.hairGold,8);
 }
 // Choker and shell pendant
 torus(outfit,'Thin gold choker',[0,1.18,0],.05,.005,M.gold,[Math.PI/2,0,0]);
 sphere(outfit,'Rose quartz shell pendant',[0,1.145,.103],[.014,.018,.008],M.rose,12);

 // Assign semantic visibility groups
 root.userData.parts={hair:hairGroup,outfit,armor,weapons,tail:tailGroup,scarf};
 root.userData.rig={hips,torsoPivot,headPivot,armL,armR,legL,legR,pony};
 root.userData.measurements={heightMeters:1.57,designHeadRatio:7.5,stage:'blockout'};
 root.position.y=0;
 return root;
}
export {createMyriam};