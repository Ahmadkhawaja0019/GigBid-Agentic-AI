import type {SVGProps} from 'react'
type Props = SVGProps<SVGSVGElement> & {size?:number}
const paths:Record<string,string>={
 BriefcaseBusiness:'M3 7h18v13H3z M8 7V4h8v3 M3 12h18',
 ShieldCheck:'M12 2 20 5v6c0 5-3 8-8 11-5-3-8-6-8-11V5z M9 12l2 2 4-4',
 Send:'M22 2 11 13 M22 2l-7 20-4-9-9-4z',
 LayoutDashboard:'M3 3h8v8H3z M13 3h8v5h-8z M13 10h8v11h-8z M3 13h8v8H3z',
 MessageSquareText:'M3 3h18v15H8l-5 4z M7 8h10 M7 12h7',
 ChartNoAxesCombined:'M3 20l6-7 4 3 8-10 M16 6h5v5',
 Settings2:'M4 6h16 M4 12h16 M4 18h16 M9 4v4 M16 10v4 M8 16v4',
 Activity:'M2 12h5l3-7 4 14 3-7h5',
 Search:'M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z M17 17l5 5',
 ArrowRight:'M4 12h16 M14 6l6 6-6 6',
 Check:'M4 12l5 5L20 6',
 X:'M5 5l14 14 M19 5L5 19',
 Menu:'M3 6h18 M3 12h18 M3 18h18'
}
function icon(name:string){return function Icon({size=20,...props}:Props){return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}><path d={paths[name]}/></svg>}}
export const BriefcaseBusiness=icon('BriefcaseBusiness'),ShieldCheck=icon('ShieldCheck'),Send=icon('Send'),LayoutDashboard=icon('LayoutDashboard'),MessageSquareText=icon('MessageSquareText'),ChartNoAxesCombined=icon('ChartNoAxesCombined'),Settings2=icon('Settings2'),Activity=icon('Activity'),Search=icon('Search'),ArrowRight=icon('ArrowRight'),Check=icon('Check'),X=icon('X'),Menu=icon('Menu')
