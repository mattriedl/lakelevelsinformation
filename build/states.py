"""The 50 states: official fish and wildlife agency, fishing license, regulations or reports, and boating pages."""
S = [l.split('|') for l in '''AL|Alabama|Outdoor Alabama (ADCNR)|https://www.outdooralabama.com/fishing|https://www.outdooralabama.com/licenses/freshwater-fishing-licenses|https://www.alea.gov/dps/marine-patrol
AK|Alaska|Alaska Department of Fish and Game|https://www.adfg.alaska.gov/index.cfm?adfg=fishingSport.main|https://www.adfg.alaska.gov/index.cfm?adfg=license.main|https://dnr.alaska.gov/parks/boating/
AZ|Arizona|Arizona Game and Fish Department|https://www.azgfd.com/fishing/|https://license.azgfd.com/|https://www.azgfd.com/boating/
AR|Arkansas|Arkansas Game and Fish Commission|https://www.agfc.com/fishing/|https://www.agfc.com/licenses/|https://www.agfc.com/things-to-do/boating/
CA|California|California Department of Fish and Wildlife|https://wildlife.ca.gov/Fishing|https://wildlife.ca.gov/Licensing/Fishing|https://dbw.parks.ca.gov/
CO|Colorado|Colorado Parks and Wildlife|https://cpw.state.co.us/fishing|https://cpw.state.co.us/activities/fishing-licenses-and-dates|https://cpw.state.co.us/activities/boating
CT|Connecticut|Connecticut DEEP|https://portal.ct.gov/deep/fishing/ct-fishing|https://portal.ct.gov/deep/fishing/general-information/fisheries-licenses-and-permits|
DE|Delaware|Delaware DNREC Fish and Wildlife|https://dnrec.delaware.gov/fish-wildlife/fishing/|https://dnrec.delaware.gov/fish-wildlife/licenses/|https://dnrec.delaware.gov/fish-wildlife/boating/
FL|Florida|Florida Fish and Wildlife Conservation Commission|https://myfwc.com/fishing/freshwater/|https://myfwc.com/license/|https://myfwc.com/boating/
GA|Georgia|Georgia Wildlife Resources Division|https://georgiawildlife.com/fishing|https://georgiawildlife.com/licenses-permits-passes|https://gadnrle.org/boating
HI|Hawaii|Hawaii Division of Aquatic Resources|https://dlnr.hawaii.gov/dar/fishing/|https://dlnr.hawaii.gov/dar/licenses-permits/|https://dlnr.hawaii.gov/dobor/
ID|Idaho|Idaho Department of Fish and Game|https://idfg.idaho.gov/fish|https://idfg.idaho.gov/licenses|https://parksandrecreation.idaho.gov/park-activity/boating/
IL|Illinois|Illinois Department of Natural Resources|https://ifishillinois.org/|https://dnr.illinois.gov/lpr.html|https://dnr.illinois.gov/boating.html
IN|Indiana|Indiana Division of Fish and Wildlife|https://www.in.gov/dnr/fish-and-wildlife/fishing/|https://www.in.gov/dnr/fish-and-wildlife/licenses-and-permits/|
IA|Iowa|Iowa Department of Natural Resources|https://www.iowadnr.gov/things-do/fishing|https://www.iowadnr.gov/things-do/fishing/fishing-licenses-laws|https://www.iowadnr.gov/things-do/boating
KS|Kansas|Kansas Department of Wildlife and Parks|https://ksoutdoors.com/Fishing|https://ksoutdoors.com/License-Permits|https://ksoutdoors.com/Boating
KY|Kentucky|Kentucky Department of Fish and Wildlife Resources|https://fw.ky.gov/Fish/Pages/default.aspx|https://fw.ky.gov/Licenses/Pages/default.aspx|https://fw.ky.gov/Boat/Pages/default.aspx
LA|Louisiana|Louisiana Department of Wildlife and Fisheries|https://www.wlf.louisiana.gov/page/recreational-fishing|https://www.wlf.louisiana.gov/page/recreational-fishing-licenses-and-permits|https://www.wlf.louisiana.gov/go-boating
ME|Maine|Maine Department of Inland Fisheries and Wildlife|https://www.maine.gov/ifw/fishing-boating/fishing/index.html|https://www.maine.gov/ifw/fishing-boating/fishing/licenses-permits/index.html|https://www.maine.gov/ifw/fishing-boating/boating/index.html
MD|Maryland|Maryland Department of Natural Resources|https://dnr.maryland.gov/fisheries/Pages/fishingreport/index.aspx|https://mdoutdoors.maryland.gov/|https://dnr.maryland.gov/boating/Pages/default.aspx
MA|Massachusetts|MassWildlife|https://www.mass.gov/freshwater-fishing|https://www.mass.gov/freshwater-fishing-license|https://www.mass.gov/orgs/office-of-fishing-and-boating-access
MI|Michigan|Michigan Department of Natural Resources|https://www.michigan.gov/dnr/things-to-do/fishing|https://www.michigan.gov/dnr/buy-and-apply|https://www.michigan.gov/dnr/things-to-do/boating
MN|Minnesota|Minnesota Department of Natural Resources|https://www.dnr.state.mn.us/fishing/index.html|https://www.dnr.state.mn.us/licenses/fishing/index.html|https://www.dnr.state.mn.us/boating/index.html
MS|Mississippi|Mississippi Department of Wildlife, Fisheries, and Parks|https://www.mdwfp.com/fishing-boating|https://www.mdwfp.com/fishing-license-requirements|https://www.mdwfp.com/fishing-boating
MO|Missouri|Missouri Department of Conservation|https://mdc.mo.gov/fishing|https://mdc.mo.gov/permits|https://www.mshp.dps.missouri.gov/MSHPWeb/WaterPatrol/index.html
MT|Montana|Montana Fish, Wildlife and Parks|https://fwp.mt.gov/fish|https://fwp.mt.gov/buyandapply|https://fwp.mt.gov/activities/boating
NE|Nebraska|Nebraska Game and Parks Commission|https://outdoornebraska.gov/fish/|https://outdoornebraska.gov/permits/|https://outdoornebraska.gov/recreation/boating/
NV|Nevada|Nevada Department of Wildlife|https://www.ndow.org/get-outside/fishing-stocking-reports/|https://www.ndow.org/apply-buy/fishing/|https://www.ndow.org/get-outside/boating-rules-regulations/
NH|New Hampshire|New Hampshire Fish and Game Department|https://www.wildlife.nh.gov/fishing-new-hampshire|https://www.wildlife.nh.gov/licensing|https://www.wildlife.nh.gov/access-boating-and-fishing
NJ|New Jersey|New Jersey Fish and Wildlife|https://dep.nj.gov/njfw/fishing/freshwater/|https://dep.nj.gov/njfw/licenses-and-permits/|
NM|New Mexico|New Mexico Department of Wildlife|https://wildlife.dgf.nm.gov/fishing/|https://wildlife.dgf.nm.gov/fishing/licenses-permits/|https://www.emnrd.nm.gov/spd/activities/boating-2/
NY|New York|New York State DEC|https://dec.ny.gov/things-to-do/freshwater-fishing|https://dec.ny.gov/regulatory/permits-licenses/sporting-and-use|https://parks.ny.gov/boating/
NC|North Carolina|North Carolina Wildlife Resources Commission|https://www.ncwildlife.gov/fishing|https://www.gooutdoorsnorthcarolina.com/|https://www.ncwildlife.gov/boating
ND|North Dakota|North Dakota Game and Fish Department|https://gf.nd.gov/fishing|https://gf.nd.gov/buy-apply|https://gf.nd.gov/fishing#boating
OH|Ohio|Ohio Division of Wildlife|https://ohiodnr.gov/buy-and-apply/hunting-fishing-boating/fishing-resources|https://ohiodnr.gov/buy-and-apply|https://ohiodnr.gov/buy-and-apply/hunting-fishing-boating/boating-resources
OK|Oklahoma|Oklahoma Department of Wildlife Conservation|https://www.wildlifedepartment.com/fishing|https://www.wildlifedepartment.com/licensing|
OR|Oregon|Oregon Department of Fish and Wildlife|https://myodfw.com/fishing|https://odfw.huntfishoregon.com/login|https://www.oregon.gov/osmb/pages/index.aspx
PA|Pennsylvania|Pennsylvania Fish and Boat Commission|https://www.pa.gov/agencies/fishandboat/fishing|https://www.pa.gov/agencies/fishandboat|https://www.pa.gov/agencies/fishandboat/boating
RI|Rhode Island|Rhode Island DEM|https://dem.ri.gov/natural-resources-bureau/fish-wildlife/freshwater-fishing/freshwater-fishing-faqs|https://dem.ri.gov/huntfish|https://dem.ri.gov/natural-resources-bureau/boating-registration-licenses
SC|South Carolina|South Carolina Department of Natural Resources|https://www.dnr.sc.gov/fishing.html|https://www.dnr.sc.gov/licensing.html|https://www.dnr.sc.gov/boating.html
SD|South Dakota|South Dakota Game, Fish and Parks|https://gfp.sd.gov/fish/|https://gfp.sd.gov/hunt-fish-license/|https://gfp.sd.gov/boating/
TN|Tennessee|Tennessee Wildlife Resources Agency|https://www.tn.gov/twra/fishing.html|https://www.tn.gov/twra/license-sales.html|https://www.tn.gov/twra/boating.html
TX|Texas|Texas Parks and Wildlife Department|https://tpwd.texas.gov/fishboat/fish/|https://tpwd.texas.gov/regulations/outdoor-annual/licenses/fishing-licenses-stamps-tags-packages|https://tpwd.texas.gov/fishboat/boat/
UT|Utah|Utah Division of Wildlife Resources|https://wildlife.utah.gov/fishing|https://wildlife.utah.gov/licenses|https://recreation.utah.gov/boating/
VT|Vermont|Vermont Fish and Wildlife Department|https://vtfishandwildlife.com/fish|https://vtfishandwildlife.com/licenses-and-lotteries|https://vtfishandwildlife.com/fish/boating-in-vermont
VA|Virginia|Virginia Department of Wildlife Resources|https://dwr.virginia.gov/fishing/|https://dwr.virginia.gov/licenses/|https://dwr.virginia.gov/boating/
WA|Washington|Washington Department of Fish and Wildlife|https://wdfw.wa.gov/fishing|https://wdfw.wa.gov/licenses/fishing|https://parks.wa.gov/find-activity/activity-search/boating
WV|West Virginia|West Virginia Division of Natural Resources|https://wvdnr.gov/fishing/|https://wvdnr.gov/buy-a-license/|https://wvdnr.gov/lands-waters/boating/
WI|Wisconsin|Wisconsin Department of Natural Resources|https://dnr.wisconsin.gov/topic/Fishing|https://dnr.wisconsin.gov/permits|https://dnr.wisconsin.gov/topic/Boat
WY|Wyoming|Wyoming Game and Fish Department|https://wgfd.wyo.gov/fishing-boating|https://wgfd.wyo.gov/licenses-applications|https://wgfd.wyo.gov/fishing-boating/boating-watercraft'''.split('\n')]
STATES = {s[0]: dict(ab=s[0], name=s[1], slug=s[1].lower().replace(' ', '-'), agency=s[2], fish=s[3], lic=s[4], boat=s[5]) for s in S}
