import { PHASE_DEVELOPMENT_SERVER } from 'next/constants.js'
export default function config(phase){
 return {devIndicators:false,...(phase===PHASE_DEVELOPMENT_SERVER?{
 async rewrites(){return [{source:'/api/:path*',destination:'http://localhost:8000/api/:path*'}]}
 }:{output:'export'})}
}
