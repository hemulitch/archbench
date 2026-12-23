import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [ workspace, mode ] = process.argv.slice( 2 );
const moduleURL = pathToFileURL( resolve( workspace, 'src/Three.js' ) );
const { BufferGeometry, Material, Mesh, Line, Points } = await import( moduleURL );
const results = {};

for ( const RenderObject of [ Mesh, Line, Points ] ) {

	const geometry = new BufferGeometry();
	const first = new Material();
	first.name = 'first';
	const second = new Material();
	second.name = 'second';
	const source = new RenderObject( geometry, [ first, second, first ] );
	const clone = source.clone();
	const name = RenderObject.name;

	if ( mode === 'feature' ) {

		const preserved = clone.material.map( ( material ) => material.name ).join( ',' ) === 'first,second,first';
		clone.material[ 0 ] = new Material();
		clone.material.pop();
		const separate = source.material.length === 3 && source.material[ 0 ] === first;
		results[ name + ' has independent material slots' ] = preserved && separate;

	} else if ( mode === 'resources' ) {

		first.opacity = 0.25;
		results[ name + ' shares materials after cloning' ] = clone.material[ 0 ] === first &&
			clone.material[ 1 ] === second && clone.material[ 2 ] === first && clone.material[ 0 ].opacity === 0.25;

	} else if ( mode === 'regression' ) {

		const single = new RenderObject( geometry, first ).clone();
		results[ name + ' retains single material and geometry' ] = single.material === first && single.geometry === geometry;

	} else {

		throw new Error( `Unknown test mode ${mode}` );

	}

}

console.log( JSON.stringify( results ) );
