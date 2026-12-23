import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [ workspace, mode ] = process.argv.slice( 2 );
const moduleURL = pathToFileURL( resolve( workspace, 'src/Three.js' ) );
const { Object3D, ObjectLoader, PerspectiveCamera, Vector3 } = await import( moduleURL );
const loader = new ObjectLoader();
const camera = new PerspectiveCamera( 52, 1.5, 0.1, 150 );
const target = new Vector3( 0, 0, 0 );

camera.position.set( 1, 2, 5 );

if ( mode === 'feature' ) {

	camera.up.set( 0, 0, 1 );
	camera.lookAt( target );
	const document = JSON.parse( JSON.stringify( camera.toJSON() ) );
	const loaded = loader.parse( document );
	loaded.lookAt( target );
	console.log( JSON.stringify( {
		'camera JSON preserves a custom up vector': JSON.stringify( document.object.up ) === '[0,0,1]',
		'loaded camera preserves the up vector': loaded.up.equals( camera.up ),
		'loaded camera keeps the lookAt orientation': 1 - Math.abs( loaded.quaternion.dot( camera.quaternion ) ) < 1e-12,
	} ) );

} else if ( mode === 'legacy' ) {

	const document = {
		metadata: { version: 4.5, type: 'Object', generator: 'Object3D.toJSON' },
		object: {
			uuid: '206a2863-ed18-44f4-aa46-742544577379',
			type: 'PerspectiveCamera',
			matrix: [ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 2, 5, 1 ],
			fov: 52, zoom: 1, near: 0.1, far: 150, focus: 10, aspect: 1.5,
			filmGauge: 35, filmOffset: 0,
		},
	};
	Object3D.DEFAULT_UP.set( 0, 0, 1 );
	try {

		const loaded = loader.parse( document );
		console.log( JSON.stringify( loaded.up.equals( Object3D.DEFAULT_UP ) ) );

	} catch ( error ) {

		if ( ! ( error instanceof TypeError ) ) throw error;
		console.log( JSON.stringify( false ) );

	}

} else if ( mode === 'regression' ) {

	const root = new Object3D();
	root.name = 'scene-root';
	root.visible = false;
	camera.updateMatrix();
	root.add( camera );
	const loaded = loader.parse( JSON.parse( JSON.stringify( root.toJSON() ) ) );
	console.log( JSON.stringify( {
		'object JSON preserves name and visibility': loaded.name === root.name && loaded.visible === root.visible,
		'object JSON preserves child camera projection and position': loaded.children.length === 1 &&
			loaded.children[ 0 ].isPerspectiveCamera &&
			loaded.children[ 0 ].position.equals( camera.position ) &&
			loaded.children[ 0 ].projectionMatrix.equals( camera.projectionMatrix ),
	} ) );

} else {

	throw new Error( `Unknown test mode ${mode}` );

}
