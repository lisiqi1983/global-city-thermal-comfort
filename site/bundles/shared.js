const webPlaces={"countries":{"SEN":{"en":"Senegal","es":"Senegal","zh-Hans":"塞内加尔"},"GMB":{"en":"Gambia","es":"Gambia","zh-Hans":"冈比亚"},"SLE":{"en":"Sierra Leone","es":"Sierra Leona","zh-Hans":"塞拉利昂"},"LBR":{"en":"Liberia","es":"Liberia","zh-Hans":"利比里亚"},"ITA":{"en":"Italy","es":"Italia","zh-Hans":"意大利"},"COG":{"en":"Congo","es":"Congo","zh-Hans":"刚果（布）"},"BGR":{"en":"Bulgaria","es":"Bulgaria","zh-Hans":"保加利亚"},"MOZ":{"en":"Mozambique","es":"Mozambique","zh-Hans":"莫桑比克"},"BHR":{"en":"Bahrain","es":"Baréin","zh-Hans":"巴林"},"QAT":{"en":"Qatar","es":"Catar","zh-Hans":"卡塔尔"},"SGP":{"en":"Singapore","es":"Singapur","zh-Hans":"新加坡"},"BOL":{"en":"Bolivia (Plurinational State of)","es":"Bolivia","zh-Hans":"玻利维亚"},"ARG":{"en":"Argentina","es":"Argentina","zh-Hans":"阿根廷"},"PRY":{"en":"Paraguay","es":"Paraguay","zh-Hans":"巴拉圭"},"MRT":{"en":"Mauritania","es":"Mauritania","zh-Hans":"毛里塔尼亚"},"PRT":{"en":"Portugal","es":"Portugal","zh-Hans":"葡萄牙"},"EGY":{"en":"Egypt","es":"Egipto","zh-Hans":"埃及"},"BDI":{"en":"Burundi","es":"Burundi","zh-Hans":"布隆迪"},"KWT":{"en":"Kuwait","es":"Kuwait","zh-Hans":"科威特"},"ARE":{"en":"United Arab Emirates","es":"Emiratos Árabes Unidos","zh-Hans":"阿拉伯联合酋长国"},"MNG":{"en":"Mongolia","es":"Mongolia","zh-Hans":"蒙古"},"AUS":{"en":"Australia","es":"Australia","zh-Hans":"澳大利亚"},"KOR":{"en":"Republic of Korea","es":"Corea del Sur","zh-Hans":"韩国"},"JPN":{"en":"Japan","es":"Japón","zh-Hans":"日本"},"CAN":{"en":"Canada","es":"Canadá","zh-Hans":"加拿大"},"NIC":{"en":"Nicaragua","es":"Nicaragua","zh-Hans":"尼加拉瓜"},"CRI":{"en":"Costa Rica","es":"Costa Rica","zh-Hans":"哥斯达黎加"},"CUB":{"en":"Cuba","es":"Cuba","zh-Hans":"古巴"},"MLI":{"en":"Mali","es":"Mali","zh-Hans":"马里"},"IRL":{"en":"Ireland","es":"Irlanda","zh-Hans":"爱尔兰"},"BFA":{"en":"Burkina Faso","es":"Burkina Faso","zh-Hans":"布基纳法索"},"NLD":{"en":"Netherlands","es":"Países Bajos","zh-Hans":"荷兰"},"LBY":{"en":"Libya","es":"Libia","zh-Hans":"利比亚"},"TCD":{"en":"Chad","es":"Chad","zh-Hans":"乍得"},"ZAF":{"en":"South Africa","es":"Sudáfrica","zh-Hans":"南非"},"PSE":{"en":"State of Palestine","es":"Territorios Palestinos","zh-Hans":"巴勒斯坦领土"},"ISR":{"en":"Israel","es":"Israel","zh-Hans":"以色列"},"LBN":{"en":"Lebanon","es":"Líbano","zh-Hans":"黎巴嫩"},"ARM":{"en":"Armenia","es":"Armenia","zh-Hans":"亚美尼亚"},"MEX":{"en":"Mexico","es":"México","zh-Hans":"墨西哥"},"HND":{"en":"Honduras","es":"Honduras","zh-Hans":"洪都拉斯"},"NER":{"en":"Niger","es":"Níger","zh-Hans":"尼日尔"},"CZE":{"en":"Czechia","es":"Chequia","zh-Hans":"捷克"},"AGO":{"en":"Angola","es":"Angola","zh-Hans":"安哥拉"},"FIN":{"en":"Finland","es":"Finlandia","zh-Hans":"芬兰"},"SRB":{"en":"Serbia","es":"Serbia","zh-Hans":"塞尔维亚"},"CAF":{"en":"Central African Republic","es":"República Centroafricana","zh-Hans":"中非共和国"},"RUS":{"en":"Russian Federation","es":"Rusia","zh-Hans":"俄罗斯"},"RWA":{"en":"Rwanda","es":"Ruanda","zh-Hans":"卢旺达"},"LKA":{"en":"Sri Lanka","es":"Sri Lanka","zh-Hans":"斯里兰卡"},"PAN":{"en":"Panama","es":"Panamá","zh-Hans":"巴拿马"},"URY":{"en":"Uruguay","es":"Uruguay","zh-Hans":"乌拉圭"},"GIN":{"en":"Guinea","es":"Guinea","zh-Hans":"几内亚"},"DEU":{"en":"Germany","es":"Alemania","zh-Hans":"德国"},"DNK":{"en":"Denmark","es":"Dinamarca","zh-Hans":"丹麦"},"BLR":{"en":"Belarus","es":"Bielorrusia","zh-Hans":"白俄罗斯"},"SAU":{"en":"Saudi Arabia","es":"Arabia Saudí","zh-Hans":"沙特阿拉伯"},"AFG":{"en":"Afghanistan","es":"Afganistán","zh-Hans":"阿富汗"},"ECU":{"en":"Ecuador","es":"Ecuador","zh-Hans":"厄瓜多尔"},"TGO":{"en":"Togo","es":"Togo","zh-Hans":"多哥"},"CMR":{"en":"Cameroon","es":"Camerún","zh-Hans":"喀麦隆"},"GRC":{"en":"Greece","es":"Grecia","zh-Hans":"希腊"},"JOR":{"en":"Jordan","es":"Jordania","zh-Hans":"约旦"},"SLV":{"en":"El Salvador","es":"El Salvador","zh-Hans":"萨尔瓦多"},"COL":{"en":"Colombia","es":"Colombia","zh-Hans":"哥伦比亚"},"DZA":{"en":"Algeria","es":"Argelia","zh-Hans":"阿尔及利亚"},"HUN":{"en":"Hungary","es":"Hungría","zh-Hans":"匈牙利"},"KGZ":{"en":"Kyrgyzstan","es":"Kirguistán","zh-Hans":"吉尔吉斯斯坦"},"NZL":{"en":"New Zealand","es":"Nueva Zelanda","zh-Hans":"新西兰"},"AUT":{"en":"Austria","es":"Austria","zh-Hans":"奥地利"},"TUR":{"en":"Türkiye","es":"Turquía","zh-Hans":"土耳其"},"TKM":{"en":"Turkmenistan","es":"Turkmenistán","zh-Hans":"土库曼斯坦"},"PAK":{"en":"Pakistan","es":"Pakistán","zh-Hans":"巴基斯坦"},"VEN":{"en":"Venezuela (Bolivarian Republic of)","es":"Venezuela","zh-Hans":"委内瑞拉"},"BEL":{"en":"Belgium","es":"Bélgica","zh-Hans":"比利时"},"TJK":{"en":"Tajikistan","es":"Tayikistán","zh-Hans":"塔吉克斯坦"},"KHM":{"en":"Cambodia","es":"Camboya","zh-Hans":"柬埔寨"},"USA":{"en":"United States of America","es":"Estados Unidos","zh-Hans":"美国"},"GHA":{"en":"Ghana","es":"Ghana","zh-Hans":"加纳"},"NGA":{"en":"Nigeria","es":"Nigeria","zh-Hans":"尼日利亚"},"HTI":{"en":"Haiti","es":"Haití","zh-Hans":"海地"},"BRA":{"en":"Brazil","es":"Brasil","zh-Hans":"巴西"},"TUN":{"en":"Tunisia","es":"Túnez","zh-Hans":"突尼斯"},"ZWE":{"en":"Zimbabwe","es":"Zimbabue","zh-Hans":"津巴布韦"},"SYR":{"en":"Syrian Arab Republic","es":"Siria","zh-Hans":"叙利亚"},"IRQ":{"en":"Iraq","es":"Irak","zh-Hans":"伊拉克"},"IRN":{"en":"Iran (Islamic Republic of)","es":"Irán","zh-Hans":"伊朗"},"DOM":{"en":"Dominican Republic","es":"República Dominicana","zh-Hans":"多米尼加共和国"},"ZMB":{"en":"Zambia","es":"Zambia","zh-Hans":"赞比亚"},"MYS":{"en":"Malaysia","es":"Malasia","zh-Hans":"马来西亚"},"SWE":{"en":"Sweden","es":"Suecia","zh-Hans":"瑞典"},"KAZ":{"en":"Kazakhstan","es":"Kazajistán","zh-Hans":"哈萨克斯坦"},"NPL":{"en":"Nepal","es":"Nepal","zh-Hans":"尼泊尔"},"MAR":{"en":"Morocco","es":"Marruecos","zh-Hans":"摩洛哥"},"BEN":{"en":"Benin","es":"Benín","zh-Hans":"贝宁"},"IDN":{"en":"Indonesia","es":"Indonesia","zh-Hans":"印度尼西亚"},"COD":{"en":"Democratic Republic of the Congo","es":"República Democrática del Congo","zh-Hans":"刚果（金）"},"UGA":{"en":"Uganda","es":"Uganda","zh-Hans":"乌干达"},"SOM":{"en":"Somalia","es":"Somalia","zh-Hans":"索马里"},"MDG":{"en":"Madagascar","es":"Madagascar","zh-Hans":"马达加斯加"},"IND":{"en":"India","es":"India","zh-Hans":"印度"},"VNM":{"en":"Viet Nam","es":"Vietnam","zh-Hans":"越南"},"PER":{"en":"Peru","es":"Perú","zh-Hans":"秘鲁"},"KEN":{"en":"Kenya","es":"Kenia","zh-Hans":"肯尼亚"},"PHL":{"en":"Philippines","es":"Filipinas","zh-Hans":"菲律宾"},"GTM":{"en":"Guatemala","es":"Guatemala","zh-Hans":"危地马拉"},"UKR":{"en":"Ukraine","es":"Ucrania","zh-Hans":"乌克兰"},"GBR":{"en":"United Kingdom","es":"Reino Unido","zh-Hans":"英国"},"THA":{"en":"Thailand","es":"Tailandia","zh-Hans":"泰国"},"ROU":{"en":"Romania","es":"Rumanía","zh-Hans":"罗马尼亚"},"AZE":{"en":"Azerbaijan","es":"Azerbaiyán","zh-Hans":"阿塞拜疆"},"CHL":{"en":"Chile","es":"Chile","zh-Hans":"智利"},"FRA":{"en":"France","es":"Francia","zh-Hans":"法国"},"UZB":{"en":"Uzbekistan","es":"Uzbekistán","zh-Hans":"乌兹别克斯坦"},"MMR":{"en":"Myanmar","es":"Myanmar (Birmania)","zh-Hans":"缅甸"},"CIV":{"en":"Côte d'Ivoire","es":"Côte d’Ivoire","zh-Hans":"科特迪瓦"},"ESP":{"en":"Spain","es":"España","zh-Hans":"西班牙"},"TZA":{"en":"United Republic of Tanzania","es":"Tanzania","zh-Hans":"坦桑尼亚"},"POL":{"en":"Poland","es":"Polonia","zh-Hans":"波兰"},"PRK":{"en":"Dem. People's Republic of Korea","es":"Corea del Norte","zh-Hans":"朝鲜"},"SDN":{"en":"Sudan","es":"Sudán","zh-Hans":"苏丹"},"YEM":{"en":"Yemen","es":"Yemen","zh-Hans":"也门"},"BGD":{"en":"Bangladesh","es":"Bangladés","zh-Hans":"孟加拉国"},"ETH":{"en":"Ethiopia","es":"Etiopía","zh-Hans":"埃塞俄比亚"},"MAC":{"en":"China, Macao SAR","es":"RAE de Macao (China)","zh-Hans":"中国澳门特别行政区"},"HKG":{"en":"China, Hong Kong SAR","es":"RAE de Hong Kong (China)","zh-Hans":"中国香港特别行政区"},"TWN":{"en":"China, Taiwan Province of China","es":"Taiwán","zh-Hans":"台湾"},"CHN":{"en":"China","es":"China","zh-Hans":"中国"}},"cities":{"33":{"names":{"en":"Dakar","zh-Hans":"达喀尔"}},"34":{"names":{"en":"Serrekunda"}},"41":{"names":{"en":"Freetown","zh-Hans":"弗里敦"}},"44":{"names":{"en":"Monrovia","zh-Hans":"蒙罗维亚"}},"61":{"names":{"en":"Turin"},"local":"Torino"},"76":{"names":{"en":"Pointe-Noire","zh-Hans":"黑角"}},"100":{"names":{"en":"Sofia","es":"Sofía","zh-Hans":"索非亚"},"local":"София"},"116":{"names":{"en":"Maputo","zh-Hans":"马普托"}},"140":{"names":{"en":"Manama"},"local":"المنامة"},"141":{"names":{"en":"Doha"},"local":"الدوحة"},"165":{"names":{"en":"Singapore","es":"Singapur","zh-Hans":"新加坡"},"local":"新加坡"},"197":{"names":{"en":"La Paz","zh-Hans":"拉巴斯"}},"198":{"names":{"en":"Mendoza","zh-Hans":"门多萨"}},"202":{"names":{"en":"Asunción","zh-Hans":"亚松森"}},"207":{"names":{"en":"Nouakchott","es":"Nuakchot","zh-Hans":"努瓦克肖特"},"local":"نواكشوط"},"217":{"names":{"en":"Lisbon","es":"Lisboa","zh-Hans":"里斯本"},"local":"Lisboa"},"275":{"names":{"en":"Alexandria"},"local":"الإسكندرية"},"279":{"names":{"en":"Bujumbura","zh-Hans":"布琼布拉"}},"305":{"names":{"en":"Kuwait City"},"local":"مدينة الكويت"},"309":{"names":{"en":"Abu Dhabi"},"local":"أبوظبي"},"320":{"names":{"en":"Ulaanbaatar","es":"Ulán Bator","zh-Hans":"乌兰巴托"},"local":"Улаанбаатар"},"330":{"names":{"en":"Perth","zh-Hans":"珀斯"}},"332":{"names":{"en":"Seoul","es":"Seúl","zh-Hans":"首尔"},"local":"서울"},"334":{"names":{"en":"Sapporo","zh-Hans":"札幌"},"local":"札幌"},"341":{"names":{"en":"Vancouver","zh-Hans":"温哥华"}},"345":{"names":{"en":"Managua","zh-Hans":"马那瓜"}},"346":{"names":{"en":"San José","zh-Hans":"圣何塞"}},"350":{"names":{"en":"Havana","es":"La Habana","zh-Hans":"哈瓦那"},"local":"La Habana"},"374":{"names":{"en":"Bamako","zh-Hans":"巴马科"}},"377":{"names":{"en":"Dublin","es":"Dublín","zh-Hans":"都柏林"},"local":"Baile Átha Cliath"},"378":{"names":{"en":"Bobo-Dioulasso"}},"387":{"names":{"en":"Rotterdam","zh-Hans":"鹿特丹"}},"400":{"names":{"en":"Tripoli","es":"Trípoli","zh-Hans":"的黎波里"},"local":"طرابلس"},"407":{"names":{"en":"N'Djaména"}},"413":{"names":{"en":"Cape Town","es":"Ciudad del Cabo","zh-Hans":"开普敦"},"local":"Kaapstad"},"438":{"names":{"en":"Gaza","zh-Hans":"加沙"},"local":"غزة"},"439":{"names":{"en":"Tel Aviv"},"local":"תל אביב"},"441":{"names":{"en":"Beirut","zh-Hans":"贝鲁特"},"local":"بيروت"},"451":{"names":{"en":"Yerevan","es":"Ereván","zh-Hans":"埃里温"},"local":"Երևան"},"488":{"names":{"en":"Tijuana","zh-Hans":"蒂华纳"}},"492":{"names":{"en":"San Pedro Sula"}},"530":{"names":{"en":"Niamey","zh-Hans":"尼亚美"}},"542":{"names":{"en":"Prague","es":"Praga","zh-Hans":"布拉格"},"local":"Praha"},"546":{"names":{"en":"Cabinda","zh-Hans":"卡宾达"}},"554":{"names":{"en":"Brazzaville","zh-Hans":"布拉柴维尔"}},"555":{"names":{"en":"Helsinki","zh-Hans":"赫尔辛基"}},"556":{"names":{"en":"Belgrade","es":"Belgrado","zh-Hans":"贝尔格莱德"},"local":"Београд"},"564":{"names":{"en":"Bangui","zh-Hans":"班吉"}},"568":{"names":{"en":"Saint Petersburg","zh-Hans":"圣彼得堡"},"local":"Санкт-Петербург"},"580":{"names":{"en":"Kigali","zh-Hans":"基加利"}},"615":{"names":{"en":"Sri Jayawardenepura Kotte - Colombo"},"local":"ශ්‍රී ජයවර්ධනපුර කෝට්ටේ – කොළඹ"},"640":{"names":{"en":"Panama City"},"local":"Ciudad de Panamá"},"648":{"names":{"en":"Cochabamba","zh-Hans":"科恰班巴"}},"652":{"names":{"en":"Montevideo","zh-Hans":"蒙得维的亚"}},"655":{"names":{"en":"Coyah (Conakry)"}},"675":{"names":{"en":"Essen"}},"680":{"names":{"en":"Copenhagen","es":"Copenhague","zh-Hans":"哥本哈根"},"local":"København"},"704":{"names":{"en":"Minsk","zh-Hans":"明斯克"},"local":"Мінск"},"728":{"names":{"en":"Medina"},"local":"المدينة المنورة"},"742":{"names":{"en":"Herat"},"local":"هرات"},"772":{"names":{"en":"Guayaquil","zh-Hans":"瓜亚基尔"}},"801":{"names":{"en":"Lomé","zh-Hans":"洛美"}},"813":{"names":{"en":"Douala","es":"Duala","zh-Hans":"杜阿拉"}},"833":{"names":{"en":"Athens","es":"Atenas","zh-Hans":"雅典"},"local":"Αθήνα"},"850":{"names":{"en":"Amman","es":"Ammán","zh-Hans":"安曼"},"local":"عمّان"},"865":{"names":{"en":"Dubai","es":"Dubái","zh-Hans":"迪拜"},"local":"دبي"},"884":{"names":{"en":"Fukuoka"},"local":"福岡"},"893":{"names":{"en":"San Salvador"}},"899":{"names":{"en":"Cali","zh-Hans":"卡利"}},"922":{"names":{"en":"Oran"},"local":"وهران"},"939":{"names":{"en":"Luanda","zh-Hans":"罗安达"}},"942":{"names":{"en":"Budapest","zh-Hans":"布达佩斯"}},"987":{"names":{"en":"Bishkek","zh-Hans":"比什凯克"},"local":"Бишкек"},"1001":{"names":{"en":"Kitakyushu"},"local":"北九州"},"1005":{"names":{"en":"Auckland","zh-Hans":"奥克兰"},"local":"Tāmaki Makaurau"},"1054":{"names":{"en":"Vienna","es":"Viena","zh-Hans":"维也纳"},"local":"Wien"},"1069":{"names":{"en":"Izmir"},"local":"İzmir"},"1086":{"names":{"en":"Jeddah"},"local":"جدة"},"1095":{"names":{"en":"Ashgabat","es":"Asjabad","zh-Hans":"阿什哈巴德"},"local":"Aşgabat"},"1101":{"names":{"en":"Quetta"},"local":"کوئٹہ"},"1126":{"names":{"en":"Calgary"}},"1132":{"names":{"en":"Maracaibo"}},"1157":{"names":{"en":"Brussels","es":"Bruselas","zh-Hans":"布鲁塞尔"},"local":"Bruxelles"},"1160":{"names":{"en":"Cologne"},"local":"Köln"},"1169":{"names":{"en":"Lubango"}},"1212":{"names":{"en":"Dushanbe","es":"Dusambé","zh-Hans":"杜尚别"},"local":"Душанбе"},"1225":{"names":{"en":"Phnom Penh","zh-Hans":"金边"},"local":"ភ្នំពេញ"},"1233":{"names":{"en":"San Francisco","zh-Hans":"旧金山"}},"1260":{"names":{"en":"Sekondi-Takoradi"}},"1265":{"names":{"en":"Lagos","zh-Hans":"拉各斯"}},"1343":{"names":{"en":"Tegucigalpa","zh-Hans":"特古西加尔巴"}},"1351":{"names":{"en":"Port-au-Prince","es":"Puerto Príncipe","zh-Hans":"太子港"},"local":"Pòtoprens"},"1354":{"names":{"en":"Santa Cruz de la Sierra"}},"1356":{"names":{"en":"Manaus","es":"Manaos","zh-Hans":"马瑙斯"}},"1378":{"names":{"en":"Tunis","es":"Túnez","zh-Hans":"突尼斯"},"local":"تونس العاصمة"},"1398":{"names":{"en":"Harare","zh-Hans":"哈拉雷"}},"1402":{"names":{"en":"East Jerusalem"},"local":"القدس الشرقية"},"1404":{"names":{"en":"Damascus","es":"Damasco","zh-Hans":"大马士革"},"local":"دمشق"},"1410":{"names":{"en":"Mosul"},"local":"الموصل"},"1412":{"names":{"en":"Tabriz"},"local":"تبریز"},"1455":{"names":{"en":"Santo Domingo","zh-Hans":"圣多明各"}},"1468":{"names":{"en":"Kumasi"}},"1498":{"names":{"en":"Lusaka","zh-Hans":"卢萨卡"}},"1513":{"names":{"en":"Mecca"},"local":"مكة المكرمة"},"1542":{"names":{"en":"Oakland","zh-Hans":"奥克兰"}},"1601":{"names":{"en":"Aleppo"},"local":"حلب"},"1629":{"names":{"en":"Kuala Lumpur","zh-Hans":"吉隆坡"}},"1634":{"names":{"en":"Melbourne","zh-Hans":"墨尔本"}},"1672":{"names":{"en":"Stockholm","es":"Estocolmo","zh-Hans":"斯德哥尔摩"}},"1705":{"names":{"en":"Astana"},"local":"Астана"},"1712":{"names":{"en":"Kathmandu","es":"Katmandú","zh-Hans":"加德满都"},"local":"काठमाडौं"},"1725":{"names":{"en":"Los Angeles","es":"Los Ángeles","zh-Hans":"洛杉矶"}},"1742":{"names":{"en":"Marrakesh"},"local":"مراكش"},"1748":{"names":{"en":"Ouagadougou","es":"Uagadugú","zh-Hans":"瓦加杜古"}},"1752":{"names":{"en":"Cotonou"}},"1754":{"names":{"en":"Amsterdam","es":"Ámsterdam","zh-Hans":"阿姆斯特丹"}},"1806":{"names":{"en":"Medan"}},"1829":{"names":{"en":"Touba"}},"1848":{"names":{"en":"Milan"},"local":"Milano"},"1854":{"names":{"en":"Kinshasa","zh-Hans":"金沙萨"}},"1866":{"names":{"en":"Kampala","zh-Hans":"坎帕拉"}},"1960":{"names":{"en":"Hargeisa"},"local":"Hargeysa"},"1961":{"names":{"en":"Antananarivo","zh-Hans":"安塔那那利佛"}},"1967":{"names":{"en":"Srinagar"},"local":"श्रीनगर"},"1975":{"names":{"en":"Hanoi"},"local":"Hà Nội"},"1987":{"names":{"en":"Lima","zh-Hans":"利马"}},"2033":{"names":{"en":"Nairobi","zh-Hans":"内罗毕"}},"2059":{"names":{"en":"Angeles"},"local":"Lungsod ng Angeles"},"2063":{"names":{"en":"Guatemala City"},"local":"Ciudad de Guatemala"},"2076":{"names":{"en":"Casablanca","zh-Hans":"卡萨布兰卡"},"local":"الدار البيضاء"},"2139":{"names":{"en":"Sydney","es":"Sídney","zh-Hans":"悉尼"}},"2178":{"names":{"en":"Kyiv","es":"Kiev","zh-Hans":"基辅"},"local":"Київ"},"2214":{"names":{"en":"Daejeon"},"local":"대전"},"2236":{"names":{"en":"Liverpool","zh-Hans":"利物浦"}},"2286":{"names":{"en":"Bangkok","zh-Hans":"曼谷"},"local":"กรุงเทพมหานคร"},"2295":{"names":{"en":"San Diego","zh-Hans":"圣迭戈"}},"2324":{"names":{"en":"Yaoundé","zh-Hans":"雅温得"}},"2329":{"names":{"en":"Bucharest","es":"Bucarest","zh-Hans":"布加勒斯特"},"local":"București"},"2345":{"names":{"en":"Erbil"},"local":"أربيل"},"2348":{"names":{"en":"Baku","es":"Bakú","zh-Hans":"巴库"},"local":"Bakı"},"2354":{"names":{"en":"Shymkent"},"local":"Шымкент"},"2369":{"names":{"en":"Manila","zh-Hans":"马尼拉"},"local":"Maynila"},"2380":{"names":{"en":"Santiago","zh-Hans":"圣地亚哥"}},"2381":{"names":{"en":"Cordoba","es":"Córdoba","zh-Hans":"科尔多瓦"},"local":"Córdoba"},"2485":{"names":{"en":"Moscow","es":"Moscú","zh-Hans":"莫斯科"},"local":"Москва"},"2524":{"names":{"en":"Quito","zh-Hans":"基多"}},"2525":{"names":{"en":"Medellín","zh-Hans":"麦德林"}},"2578":{"names":{"en":"Karachi","zh-Hans":"卡拉奇"},"local":"کراچی"},"2591":{"names":{"en":"Brisbane","zh-Hans":"布里斯班"}},"2626":{"names":{"en":"Istanbul","es":"Estambul","zh-Hans":"伊斯坦布尔"},"local":"İstanbul"},"2656":{"names":{"en":"Gwangju"},"local":"광주"},"2739":{"names":{"en":"Rabat"},"local":"الرباط"},"2835":{"names":{"en":"Kirkuk"},"local":"كركوك"},"2915":{"names":{"en":"Daegu"},"local":"대구"},"2925":{"names":{"en":"Toronto","zh-Hans":"多伦多"}},"2961":{"names":{"en":"Riyadh","es":"Riad","zh-Hans":"利雅得"},"local":"الرياض"},"2965":{"names":{"en":"Almaty","zh-Hans":"阿拉木图"},"local":"Алматы"},"2974":{"names":{"en":"Johor Bahru"}},"2994":{"names":{"en":"Paris","es":"París","zh-Hans":"巴黎"}},"2996":{"names":{"en":"Ibadan"}},"3037":{"names":{"en":"Hiroshima"},"local":"広島"},"3043":{"names":{"en":"Valencia"}},"3077":{"names":{"en":"Mombasa"}},"3082":{"names":{"en":"Tashkent","es":"Taskent","zh-Hans":"塔什干"},"local":"Toshkent"},"3089":{"names":{"en":"Mandalay"},"local":"မန္တလေး"},"3099":{"names":{"en":"Guadalajara"}},"3124":{"names":{"en":"Bursa"}},"3197":{"names":{"en":"Mogadishu","es":"Mogadiscio","zh-Hans":"摩加迪沙"},"local":"Muqdisho"},"3215":{"names":{"en":"Cartagena"}},"3262":{"names":{"en":"Padang"}},"3298":{"names":{"en":"Tanta"},"local":"طنطا"},"3303":{"names":{"en":"Baghdad","es":"Bagdad","zh-Hans":"巴格达"},"local":"بغداد"},"3336":{"names":{"en":"Accra","es":"Acra","zh-Hans":"阿克拉"}},"3388":{"names":{"en":"Manchester","zh-Hans":"曼彻斯特"}},"3439":{"names":{"en":"Abidjan","es":"Abiyán","zh-Hans":"阿比让"}},"3440":{"names":{"en":"Madrid","zh-Hans":"马德里"}},"3444":{"names":{"en":"Algiers","es":"Argel","zh-Hans":"阿尔及尔"},"local":"الجزائر العاصمة"},"3462":{"names":{"en":"Karbala"},"local":"كربلاء"},"3520":{"names":{"en":"Dammam"},"local":"الدمام"},"3566":{"names":{"en":"Dar es Salaam","es":"Dar es-Salam","zh-Hans":"达累斯萨拉姆"}},"3577":{"names":{"en":"Jammu"},"local":"जम्मू"},"3595":{"names":{"en":"Rosario"}},"3645":{"names":{"en":"Montreal"},"local":"Montréal"},"3660":{"names":{"en":"Warsaw","es":"Varsovia","zh-Hans":"华沙"},"local":"Warszawa"},"3662":{"names":{"en":"Tshikapa"}},"3664":{"names":{"en":"Johannesburg","es":"Johannesburgo","zh-Hans":"约翰内斯堡"}},"3737":{"names":{"en":"Pyongyang","zh-Hans":"平壤"},"local":"평양"},"3782":{"names":{"en":"Pekanbaru"}},"3791":{"names":{"en":"Caracas","zh-Hans":"加拉加斯"}},"3861":{"names":{"en":"Al Hillah"},"local":"الحلة"},"3878":{"names":{"en":"Busan"},"local":"부산"},"3883":{"names":{"en":"Bogotá","zh-Hans":"波哥大"}},"3888":{"names":{"en":"Tangier"},"local":"طنجة"},"3928":{"names":{"en":"Barranquilla"}},"3966":{"names":{"en":"Hải Phòng","zh-Hans":"海防"}},"3979":{"names":{"en":"Birmingham","zh-Hans":"伯明翰"}},"3991":{"names":{"en":"Kharkiv"},"local":"Харків"},"3993":{"names":{"en":"El Mahalla El Kubra"},"local":"المحلة الكبرى"},"4003":{"names":{"en":"Rajkot"},"local":"राजकोट"},"4039":{"names":{"en":"Al-Najaf"},"local":"النجف"},"4068":{"names":{"en":"Lyon"}},"4156":{"names":{"en":"Rome","es":"Roma","zh-Hans":"罗马"},"local":"Roma"},"4203":{"names":{"en":"Klipgat"}},"4225":{"names":{"en":"Sacramento"}},"4244":{"names":{"en":"Pretoria"}},"4278":{"names":{"en":"Hamburg","zh-Hans":"汉堡"}},"4325":{"names":{"en":"Khartoum","es":"Jartum","zh-Hans":"喀土穆"},"local":"الخرطوم"},"4328":{"names":{"en":"Sana'a"},"local":"صنعاء"},"4352":{"names":{"en":"Ilorin"}},"4398":{"names":{"en":"Banha"},"local":"بنها"},"4408":{"names":{"en":"Peshawar"},"local":"پشاور"},"4424":{"names":{"en":"Fez"},"local":"فاس"},"4425":{"names":{"en":"Leeds","zh-Hans":"利兹"}},"4433":{"names":{"en":"Tembisa"}},"4435":{"names":{"en":"Cairo","es":"El Cairo","zh-Hans":"开罗"},"local":"القاهرة"},"4441":{"names":{"en":"Ta'izz"},"local":"تعز"},"4456":{"names":{"en":"León"}},"4459":{"names":{"en":"Buenos Aires","zh-Hans":"布宜诺斯艾利斯"}},"4483":{"names":{"en":"Amritsar"},"local":"अमृतसर"},"4490":{"names":{"en":"Osaka"},"local":"大阪"},"4497":{"names":{"en":"Belém","es":"Belén","zh-Hans":"贝伦"}},"4508":{"names":{"en":"Antalya"}},"4574":{"names":{"en":"Valencia"}},"4580":{"names":{"en":"Kananga"}},"4601":{"names":{"en":"Naha"},"local":"那覇"},"4622":{"names":{"en":"Nizhny Novgorod"},"local":"Нижний Новгород"},"4627":{"names":{"en":"Ahwaz"},"local":"اهواز"},"4703":{"names":{"en":"Kabul","zh-Hans":"喀布尔"},"local":"کابل"},"4714":{"names":{"en":"Las Vegas"}},"4715":{"names":{"en":"Torreón"}},"4726":{"names":{"en":"Naples"},"local":"Napoli"},"4837":{"names":{"en":"Sincan"}},"4858":{"names":{"en":"Phoenix","zh-Hans":"凤凰城"}},"4862":{"names":{"en":"Goiânia","zh-Hans":"戈亚尼亚"}},"4923":{"names":{"en":"Batam City"},"local":"Kota Batam"},"4924":{"names":{"en":"Cần Thơ"}},"4941":{"names":{"en":"Ankara"}},"4997":{"names":{"en":"Mesa"}},"5012":{"names":{"en":"Rostov-on-Don"},"local":"Ростов-на-Дону"},"5062":{"names":{"en":"Cebu City"},"local":"Lungsod ng Cebu"},"5068":{"names":{"en":"Barcelona"}},"5114":{"names":{"en":"Karaj"},"local":"کرج"},"5157":{"names":{"en":"Portland"}},"5182":{"names":{"en":"Palembang"}},"5188":{"names":{"en":"Ciudad Juárez","zh-Hans":"华雷斯城"}},"5196":{"names":{"en":"Kasaï-Oriental"}},"5227":{"names":{"en":"Durban"}},"5245":{"names":{"en":"Nagoya"},"local":"名古屋"},"5248":{"names":{"en":"Toluca","zh-Hans":"托卢卡"}},"5256":{"names":{"en":"El Mansura"},"local":"المنصورة"},"5262":{"names":{"en":"Basra"},"local":"البصرة"},"5264":{"names":{"en":"Tehran","es":"Teherán","zh-Hans":"德黑兰"},"local":"تهران"},"5337":{"names":{"en":"Munich"},"local":"München"},"5386":{"names":{"en":"Seattle","zh-Hans":"西雅图"}},"5407":{"names":{"en":"Bandar Lampung"}},"5433":{"names":{"en":"Yangon","es":"Yangón (Rangún)","zh-Hans":"仰光"},"local":"ရန်ကုန်"},"5435":{"names":{"en":"Ho Chi Minh City"},"local":"Thành phố Hồ Chí Minh"},"5439":{"names":{"en":"Mexico City","es":"Ciudad de México","zh-Hans":"墨西哥城"},"local":"Ciudad de México"},"5483":{"names":{"en":"Mardan"},"local":"مردان"},"5489":{"names":{"en":"Đà Nẵng","zh-Hans":"岘港"}},"5536":{"names":{"en":"Jodhpur"},"local":"जोधपुर"},"5560":{"names":{"en":"Mingora"},"local":"مینگورہ"},"5576":{"names":{"en":"Berlin","es":"Berlín","zh-Hans":"柏林"}},"5590":{"names":{"en":"Jakarta","es":"Yakarta","zh-Hans":"雅加达"}},"5593":{"names":{"en":"Sendai"},"local":"仙台"},"5822":{"names":{"en":"Hyderabad"},"local":"حیدرآباد"},"5833":{"names":{"en":"Brasília","zh-Hans":"巴西利亚"}},"5852":{"names":{"en":"Davao City"},"local":"Lungsod ng Davao"},"5884":{"names":{"en":"Isfahan"},"local":"اصفهان"},"5907":{"names":{"en":"Jalandhar"},"local":"जालंधर"},"5915":{"names":{"en":"Puebla"}},"5923":{"names":{"en":"Kazan"},"local":"Казань"},"5938":{"names":{"en":"London","es":"Londres","zh-Hans":"伦敦"}},"5956":{"names":{"en":"San Antonio"}},"5991":{"names":{"en":"Bandung","zh-Hans":"万隆"}},"5995":{"names":{"en":"Porto Alegre"}},"6006":{"names":{"en":"Khulna"},"local":"খুলনা"},"6030":{"names":{"en":"Tokyo","es":"Tokio","zh-Hans":"东京"},"local":"東京"},"6032":{"names":{"en":"Denver","zh-Hans":"丹佛"}},"6037":{"names":{"en":"Al Zaqaziq"},"local":"الزقازيق"},"6051":{"names":{"en":"Austin"}},"6086":{"names":{"en":"Tarogong"}},"6158":{"names":{"en":"Savar"},"local":"সাভার"},"6186":{"names":{"en":"Benin City"}},"6218":{"names":{"en":"Monterrey","zh-Hans":"蒙特雷"}},"6234":{"names":{"en":"Tasikmalaya","zh-Hans":"打横"}},"6237":{"names":{"en":"Houston"}},"6249":{"names":{"en":"Dhaka","es":"Daca","zh-Hans":"达卡"},"local":"ঢাকা"},"6276":{"names":{"en":"Warri"}},"6315":{"names":{"en":"Gaziantep"}},"6353":{"names":{"en":"Addis Ababa","es":"Adís Abeba","zh-Hans":"亚的斯亚贝巴"},"local":"አዲስ አበባ"},"6408":{"names":{"en":"Ahmedabad"},"local":"अहमदाबाद"},"6425":{"names":{"en":"Kishoreganj"},"local":"কিশোরগঞ্জ"},"6427":{"names":{"en":"Cirebon"}},"6446":{"names":{"en":"Curitiba","zh-Hans":"库里奇巴"}},"6504":{"names":{"en":"Ludhiana"},"local":"लुधियाना"},"6577":{"names":{"en":"Lubumbashi","zh-Hans":"卢本巴希"}},"6620":{"names":{"en":"Dallas"}},"6648":{"names":{"en":"Slawi"}},"6703":{"names":{"en":"Sarvestan"},"local":"سروستان"},"6708":{"names":{"en":"Purwokerto"}},"6712":{"names":{"en":"Otite"}},"6721":{"names":{"en":"Brahmanbaria"},"local":"ব্রাহ্মণবাড়িয়া"},"6909":{"names":{"en":"Asyut"},"local":"أسيوط"},"7017":{"names":{"en":"Islāmābād"},"local":"اسلام آباد"},"7035":{"names":{"en":"Yogyakarta"}},"7063":{"names":{"en":"Semarang"}},"7072":{"names":{"en":"Mashhad"},"local":"مشهد"},"7121":{"names":{"en":"Campinas"}},"7152":{"names":{"en":"Yekaterinburg","es":"Ekaterimburgo","zh-Hans":"叶卡捷琳堡"},"local":"Екатеринбург"},"7158":{"names":{"en":"Surakarta"}},"7167":{"names":{"en":"Multan"},"local":"ملتان"},"7221":{"names":{"en":"Sylhet"},"local":"সিলেট"},"7228":{"names":{"en":"Suhaj"},"local":"سوهاج"},"7233":{"names":{"en":"Surat"},"local":"सूरत"},"7289":{"names":{"en":"Miami"}},"7302":{"names":{"en":"Minneapolis [Saint Paul]"}},"7303":{"names":{"en":"São Paulo","zh-Hans":"圣保罗"}},"7330":{"names":{"en":"Onitsha"}},"7337":{"names":{"en":"Vadodara"},"local":"वडोदरा"},"7349":{"names":{"en":"Sargodha"},"local":"سرگودھا"},"7369":{"names":{"en":"Owerri"}},"7380":{"names":{"en":"Fort Lauderdale"}},"7397":{"names":{"en":"Luxor"},"local":"الأقصر"},"7409":{"names":{"en":"Beni","zh-Hans":"贝尼"}},"7420":{"names":{"en":"São Luís"}},"7434":{"names":{"en":"Port Harcourt"}},"7476":{"names":{"en":"Chandigarh"},"local":"चंडीगढ़"},"7486":{"names":{"en":"Novosibirsk","zh-Hans":"新西伯利亚"},"local":"Новосибирск"},"7505":{"names":{"en":"Santos","zh-Hans":"桑托斯"}},"7537":{"names":{"en":"Chattogram"},"local":"চট্টগ্রাম"},"7621":{"names":{"en":"Kutubdia"},"local":"কুতুবদিয়া"},"7656":{"names":{"en":"Aboh"}},"7704":{"names":{"en":"Abuja"}},"7724":{"names":{"en":"Faisalabad"},"local":"فیصل آباد"},"7728":{"names":{"en":"Surabaya"}},"7737":{"names":{"en":"Malang","zh-Hans":"玛琅"}},"7747":{"names":{"en":"Chicago","zh-Hans":"芝加哥"}},"7749":{"names":{"en":"Kaduna"}},"7785":{"names":{"en":"Aba"}},"7802":{"names":{"en":"Belo Horizonte"}},"7915":{"names":{"en":"Enugu"}},"7917":{"names":{"en":"Vasai-Virar"},"local":"वसई-विरार"},"7935":{"names":{"en":"Rio de Janeiro"}},"7945":{"names":{"en":"Mumbai"},"local":"मुंबई"},"8021":{"names":{"en":"Lahore"},"local":"لاہور"},"8026":{"names":{"en":"Sao Goncalo"},"local":"São Gonçalo"},"8038":{"names":{"en":"Denpasar"}},"8042":{"names":{"en":"Gujranwala"},"local":"گوجرانوالہ"},"8064":{"names":{"en":"Jaipur"},"local":"जयपुर"},"8120":{"names":{"en":"Kalyan-Dombivli"},"local":"कल्याण-डोंबिवली"},"8123":{"names":{"en":"Washington, D.C."}},"8126":{"names":{"en":"Sialkot"},"local":"سیالکوٹ"},"8172":{"names":{"en":"Baltimore"}},"8199":{"names":{"en":"Samarinda"}},"8223":{"names":{"en":"Uyo"}},"8229":{"names":{"en":"Vitória","zh-Hans":"维多利亚"}},"8270":{"names":{"en":"Philadelphia"}},"8285":{"names":{"en":"Fortaleza","zh-Hans":"福塔雷萨"}},"8297":{"names":{"en":"Makassar","es":"Makasar","zh-Hans":"望加锡"}},"8354":{"names":{"en":"New York City","es":"Nueva York","zh-Hans":"纽约"}},"8364":{"names":{"en":"New Delhi"},"local":"नई दिल्ली"},"8374":{"names":{"en":"Salvador","zh-Hans":"萨尔瓦多"}},"8376":{"names":{"en":"Saharanpur"},"local":"सहारनपुर"},"8394":{"names":{"en":"Nashik"},"local":"नाशिक"},"8435":{"names":{"en":"Kano"}},"8493":{"names":{"en":"Boston"}},"8494":{"names":{"en":"Maceió","zh-Hans":"马塞约"}},"8506":{"names":{"en":"Natal","zh-Hans":"纳塔尔"}},"8508":{"names":{"en":"Dehradun"},"local":"देहरादून"},"8535":{"names":{"en":"Recife","zh-Hans":"累西腓"}},"8550":{"names":{"en":"João Pessoa"}},"8604":{"names":{"en":"Kota"},"local":"कोटा"},"8616":{"names":{"en":"Pune"},"local":"पुणे"},"8652":{"names":{"en":"Meerut"},"local":"मेरठ"},"8846":{"names":{"en":"Maiduguri"}},"8886":{"names":{"en":"Indore"},"local":"इंदौर"},"8935":{"names":{"en":"Aligarh"},"local":"अलीगढ़"},"8971":{"names":{"en":"Agra"},"local":"आगरा"},"8979":{"names":{"en":"Moradabad"},"local":"मुरादाबाद"},"8983":{"names":{"en":"Chhatrapati Sambhajinagar"},"local":"छत्रपति संभाजीनगर"},"9121":{"names":{"en":"Gwalior"},"local":"ग्वालियर"},"9183":{"names":{"en":"Bareilly"},"local":"बरेली"},"9213":{"names":{"en":"Bhopal"},"local":"भोपाल"},"9287":{"names":{"en":"Solapur"},"local":"सोलापुर"},"9497":{"names":{"en":"Thalassery"},"local":"तलश्शेरी"},"9587":{"names":{"en":"Kozhikode"},"local":"कोझिकोड"},"9603":{"names":{"en":"Kanpur"},"local":"कानपुर"},"9663":{"names":{"en":"Ponnani"},"local":"पोन्नानी"},"9717":{"names":{"en":"Lucknow"},"local":"लखनऊ"},"9737":{"names":{"en":"Thrissur"},"local":"त्रिशूर"},"9765":{"names":{"en":"Kochi"},"local":"कोच्चि"},"9769":{"names":{"en":"Mysuru","zh-Hans":"迈索尔"},"local":"मैसूरु"},"9793":{"names":{"en":"Nagpur"},"local":"नागपुर"},"9847":{"names":{"en":"Kollam"},"local":"कोल्लम"},"9851":{"names":{"en":"Jabalpur"},"local":"जबलपुर"},"9857":{"names":{"en":"Kottayam"},"local":"कोट्टायम"},"9895":{"names":{"en":"Coimbatore"},"local":"कोयंबटूर"},"9913":{"names":{"en":"Hyderabad"},"local":"हैदराबाद"},"9949":{"names":{"en":"Bengaluru"},"local":"बेंगलुरु"},"10013":{"names":{"en":"Thiruvananthapuram"},"local":"तिरुवनंतपुरम"},"10021":{"names":{"en":"Tiruppur"},"local":"तिरुप्पुर"},"10119":{"names":{"en":"Prayagraj"},"local":"प्रयागराज"},"10215":{"names":{"en":"Salem"},"local":"सेलम"},"10281":{"names":{"en":"Gyanpur"},"local":"ज्ञानपुर"},"10301":{"names":{"en":"Madurai"},"local":"मदुरै"},"10399":{"names":{"en":"Gorakhpur"},"local":"गोरखपुर"},"10415":{"names":{"en":"Tiruchirappalli"},"local":"तिरुचिरापल्ली"},"10435":{"names":{"en":"Durg"},"local":"दुर्ग"},"10447":{"names":{"en":"Varanasi"},"local":"वाराणसी"},"10523":{"names":{"en":"Raipur"},"local":"रायपुर"},"10677":{"names":{"en":"Vijayawada"},"local":"विजयवाड़ा"},"10747":{"names":{"en":"Chennai"},"local":"चेन्नई"},"10755":{"names":{"en":"Barharia"},"local":"बड़हरिया"},"10789":{"names":{"en":"Maharajganj"},"local":"महाराजगंज"},"10889":{"names":{"en":"Dighwara"},"local":"दिघवारा"},"10971":{"names":{"en":"Mehsi"},"local":"मेहसी"},"11027":{"names":{"en":"Hajipur"},"local":"हाजीपुर"},"11039":{"names":{"en":"Patna"},"local":"पटना"},"11221":{"names":{"en":"Bibhutpur"},"local":"विभूतिपुर"},"11255":{"names":{"en":"Visakhapatnam"},"local":"विशाखापत्तनम"},"11269":{"names":{"en":"Begusarai"},"local":"बेगूसराय"},"11291":{"names":{"en":"Ranchi"},"local":"राँची"},"11445":{"names":{"en":"Dhanbad"},"local":"धनबाद"},"11460":{"names":{"en":"Macau - Zhuhai"},"local":"澳門－珠海"},"11483":{"names":{"en":"Jamshedpur"},"local":"जमशेदपुर"},"11531":{"names":{"en":"Asansol"},"local":"आसनसोल"},"11540":{"names":{"en":"Tuen Mun"},"local":"屯門"},"11566":{"names":{"en":"Tamar (Hong Kong)"},"local":"添馬（香港）"},"11573":{"names":{"en":"Bhubaneshwar"},"local":"भुवनेश्वर"},"11609":{"names":{"en":"Malda"},"local":"मालदा"},"11633":{"names":{"en":"Dhulian"},"local":"धुलियान"},"11733":{"names":{"en":"Berhampore"},"local":"बहरामपुर"},"11755":{"names":{"en":"Tamluk"},"local":"तमलुक"},"11821":{"names":{"en":"Kolkata","es":"Calcuta","zh-Hans":"加尔各答"},"local":"कोलकाता"},"11949":{"names":{"en":"Guwahati"},"local":"गुवाहाटी"},"12126":{"names":{"en":"Taichung"},"local":"臺中"},"12128":{"names":{"en":"Taipei","es":"Taipéi","zh-Hans":"台北"},"local":"臺北"},"12135":{"names":{"en":"Kaohsiung","zh-Hans":"高雄"},"local":"高雄"},"110000":{"names":{"en":"Beijing","zh-Hans":"北京市"},"local":"北京市"},"120000":{"names":{"en":"Tianjin","zh-Hans":"天津市"},"local":"天津市"},"130100":{"names":{"en":"Shijiazhuang","zh-Hans":"石家庄市"},"local":"石家庄市"},"130200":{"names":{"en":"Tangshan","zh-Hans":"唐山市"},"local":"唐山市"},"130300":{"names":{"en":"Qinhuangdao","zh-Hans":"秦皇岛市"},"local":"秦皇岛市"},"130400":{"names":{"en":"Handan","zh-Hans":"邯郸市"},"local":"邯郸市"},"130500":{"names":{"en":"Xingtai","zh-Hans":"邢台市"},"local":"邢台市"},"130600":{"names":{"en":"Baoding","zh-Hans":"保定市"},"local":"保定市"},"130700":{"names":{"en":"Zhangjiakou","zh-Hans":"张家口市"},"local":"张家口市"},"130800":{"names":{"en":"Chengde","zh-Hans":"承德市"},"local":"承德市"},"130900":{"names":{"en":"Cangzhou","zh-Hans":"沧州市"},"local":"沧州市"},"131000":{"names":{"en":"Langfang","zh-Hans":"廊坊市"},"local":"廊坊市"},"131100":{"names":{"en":"Hengshui","zh-Hans":"衡水市"},"local":"衡水市"},"140100":{"names":{"en":"Taiyuan","zh-Hans":"太原市"},"local":"太原市"},"140200":{"names":{"en":"Datong","zh-Hans":"大同市"},"local":"大同市"},"140400":{"names":{"en":"Changzhi","zh-Hans":"长治市"},"local":"长治市"},"140500":{"names":{"en":"Jincheng","zh-Hans":"晋城市"},"local":"晋城市"},"140700":{"names":{"en":"Jinzhong","zh-Hans":"晋中市"},"local":"晋中市"},"140800":{"names":{"en":"Yuncheng","zh-Hans":"运城市"},"local":"运城市"},"140900":{"names":{"en":"Xinzhou","zh-Hans":"忻州市"},"local":"忻州市"},"141000":{"names":{"en":"Linfen","zh-Hans":"临汾市"},"local":"临汾市"},"141100":{"names":{"en":"Lüliang","zh-Hans":"吕梁市"},"local":"吕梁市"},"150100":{"names":{"en":"Hohhot","zh-Hans":"呼和浩特市"},"local":"呼和浩特市"},"150200":{"names":{"en":"Baotou","zh-Hans":"包头市"},"local":"包头市"},"150400":{"names":{"en":"Chifeng","zh-Hans":"赤峰市"},"local":"赤峰市"},"150500":{"names":{"en":"Tongliao","zh-Hans":"通辽市"},"local":"通辽市"},"150600":{"names":{"en":"Ordos","zh-Hans":"鄂尔多斯市"},"local":"鄂尔多斯市"},"150700":{"names":{"en":"Hulunbuir","zh-Hans":"呼伦贝尔市"},"local":"呼伦贝尔市"},"150900":{"names":{"en":"Ulanqab","zh-Hans":"乌兰察布市"},"local":"乌兰察布市"},"210100":{"names":{"en":"Shenyang","zh-Hans":"沈阳市"},"local":"沈阳市"},"210200":{"names":{"en":"Dalian","zh-Hans":"大连市"},"local":"大连市"},"210300":{"names":{"en":"Anshan","zh-Hans":"鞍山市"},"local":"鞍山市"},"210400":{"names":{"en":"Fushun","zh-Hans":"抚顺市"},"local":"抚顺市"},"210500":{"names":{"en":"Benxi","zh-Hans":"本溪市"},"local":"本溪市"},"210600":{"names":{"en":"Dandong","zh-Hans":"丹东市"},"local":"丹东市"},"210700":{"names":{"en":"Jinzhou","zh-Hans":"锦州市"},"local":"锦州市"},"210800":{"names":{"en":"Yingkou","zh-Hans":"营口市"},"local":"营口市"},"210900":{"names":{"en":"Fuxin","zh-Hans":"阜新市"},"local":"阜新市"},"211000":{"names":{"en":"Liaoyang","zh-Hans":"辽阳市"},"local":"辽阳市"},"211100":{"names":{"en":"Panjin","zh-Hans":"盘锦市"},"local":"盘锦市"},"211200":{"names":{"en":"Tieling","zh-Hans":"铁岭市"},"local":"铁岭市"},"211300":{"names":{"en":"Chaoyang","zh-Hans":"朝阳市"},"local":"朝阳市"},"211400":{"names":{"en":"Huludao","zh-Hans":"葫芦岛市"},"local":"葫芦岛市"},"220100":{"names":{"en":"Changchun","zh-Hans":"长春市"},"local":"长春市"},"220200":{"names":{"en":"Jilin","zh-Hans":"吉林市"},"local":"吉林市"},"220500":{"names":{"en":"Tonghua","zh-Hans":"通化市"},"local":"通化市"},"220700":{"names":{"en":"Songyuan","zh-Hans":"松原市"},"local":"松原市"},"222400":{"names":{"en":"Yanbian Korean Autonomous Prefecture","zh-Hans":"延边朝鲜族自治州"},"local":"延边朝鲜族自治州","seats":{"zh-Hans":"延吉"}},"230100":{"names":{"en":"Harbin","zh-Hans":"哈尔滨市"},"local":"哈尔滨市"},"230200":{"names":{"en":"Qiqihar","zh-Hans":"齐齐哈尔市"},"local":"齐齐哈尔市"},"230300":{"names":{"en":"Jixi","zh-Hans":"鸡西市"},"local":"鸡西市"},"230600":{"names":{"en":"Daqing","zh-Hans":"大庆市"},"local":"大庆市"},"230800":{"names":{"en":"Jiamusi","zh-Hans":"佳木斯市"},"local":"佳木斯市"},"231000":{"names":{"en":"Mudanjiang","zh-Hans":"牡丹江市"},"local":"牡丹江市"},"231200":{"names":{"en":"Suihua","zh-Hans":"绥化市"},"local":"绥化市"},"310000":{"names":{"en":"Shanghai","es":"Shanghái","zh-Hans":"上海市"},"local":"上海市"},"320100":{"names":{"en":"Nanjing","zh-Hans":"南京市"},"local":"南京市"},"320200":{"names":{"en":"Wuxi","zh-Hans":"无锡市"},"local":"无锡市"},"320300":{"names":{"en":"Xuzhou","zh-Hans":"徐州市"},"local":"徐州市"},"320400":{"names":{"en":"Changzhou","zh-Hans":"常州市"},"local":"常州市"},"320500":{"names":{"en":"Suzhou","zh-Hans":"苏州市（江苏省）"},"local":"苏州市（江苏省）"},"320600":{"names":{"en":"Nantong","zh-Hans":"南通市"},"local":"南通市"},"320700":{"names":{"en":"Lianyungang","zh-Hans":"连云港市"},"local":"连云港市"},"320800":{"names":{"en":"Huai'an","zh-Hans":"淮安市"},"local":"淮安市"},"320900":{"names":{"en":"Yancheng","zh-Hans":"盐城市"},"local":"盐城市"},"321000":{"names":{"en":"Yangzhou","zh-Hans":"扬州市"},"local":"扬州市"},"321100":{"names":{"en":"Zhenjiang","zh-Hans":"镇江市"},"local":"镇江市"},"321200":{"names":{"en":"Taizhou","zh-Hans":"泰州市（江苏省）"},"local":"泰州市（江苏省）"},"321300":{"names":{"en":"Suqian","zh-Hans":"宿迁市"},"local":"宿迁市"},"330100":{"names":{"en":"Hangzhou","zh-Hans":"杭州市"},"local":"杭州市"},"330200":{"names":{"en":"Ningbo","zh-Hans":"宁波市"},"local":"宁波市"},"330300":{"names":{"en":"Wenzhou","zh-Hans":"温州市"},"local":"温州市"},"330400":{"names":{"en":"Jiaxing","zh-Hans":"嘉兴市"},"local":"嘉兴市"},"330500":{"names":{"en":"Huzhou","zh-Hans":"湖州市"},"local":"湖州市"},"330600":{"names":{"en":"Shaoxing","zh-Hans":"绍兴市"},"local":"绍兴市"},"330700":{"names":{"en":"Jinhua","zh-Hans":"金华市"},"local":"金华市"},"330800":{"names":{"en":"Quzhou","zh-Hans":"衢州市"},"local":"衢州市"},"331000":{"names":{"en":"Taizhou","zh-Hans":"台州市（浙江省）"},"local":"台州市（浙江省）"},"331100":{"names":{"en":"Lishui","zh-Hans":"丽水市"},"local":"丽水市"},"340100":{"names":{"en":"Hefei","zh-Hans":"合肥市"},"local":"合肥市"},"340200":{"names":{"en":"Wuhu","zh-Hans":"芜湖市"},"local":"芜湖市"},"340300":{"names":{"en":"Bengbu","zh-Hans":"蚌埠市"},"local":"蚌埠市"},"340400":{"names":{"en":"Huainan","zh-Hans":"淮南市"},"local":"淮南市"},"340500":{"names":{"en":"Ma'anshan","zh-Hans":"马鞍山市"},"local":"马鞍山市"},"340600":{"names":{"en":"Huaibei","zh-Hans":"淮北市"},"local":"淮北市"},"340800":{"names":{"en":"Anqing","zh-Hans":"安庆市"},"local":"安庆市"},"341100":{"names":{"en":"Chuzhou","zh-Hans":"滁州市"},"local":"滁州市"},"341200":{"names":{"en":"Fuyang","zh-Hans":"阜阳市"},"local":"阜阳市"},"341300":{"names":{"en":"Suzhou","zh-Hans":"宿州市（安徽省）"},"local":"宿州市（安徽省）"},"341500":{"names":{"en":"Lu'an","zh-Hans":"六安市"},"local":"六安市"},"341600":{"names":{"en":"Bozhou","zh-Hans":"亳州市"},"local":"亳州市"},"341800":{"names":{"en":"Xuancheng","zh-Hans":"宣城市"},"local":"宣城市"},"350100":{"names":{"en":"Fuzhou","zh-Hans":"福州市（福建省）"},"local":"福州市（福建省）"},"350200":{"names":{"en":"Xiamen","zh-Hans":"厦门市"},"local":"厦门市"},"350300":{"names":{"en":"Putian","zh-Hans":"莆田市"},"local":"莆田市"},"350400":{"names":{"en":"Sanming","zh-Hans":"三明市"},"local":"三明市"},"350500":{"names":{"en":"Quanzhou","zh-Hans":"泉州市"},"local":"泉州市"},"350600":{"names":{"en":"Zhangzhou","zh-Hans":"漳州市"},"local":"漳州市"},"350700":{"names":{"en":"Nanping","zh-Hans":"南平市"},"local":"南平市"},"350800":{"names":{"en":"Longyan","zh-Hans":"龙岩市"},"local":"龙岩市"},"350900":{"names":{"en":"Ningde","zh-Hans":"宁德市"},"local":"宁德市"},"360100":{"names":{"en":"Nanchang","zh-Hans":"南昌市"},"local":"南昌市"},"360200":{"names":{"en":"Jingdezhen","zh-Hans":"景德镇市"},"local":"景德镇市"},"360300":{"names":{"en":"Pingxiang","zh-Hans":"萍乡市"},"local":"萍乡市"},"360400":{"names":{"en":"Jiujiang","zh-Hans":"九江市"},"local":"九江市"},"360700":{"names":{"en":"Ganzhou","zh-Hans":"赣州市"},"local":"赣州市"},"360800":{"names":{"en":"Ji'an","zh-Hans":"吉安市"},"local":"吉安市"},"360900":{"names":{"en":"Yichun","zh-Hans":"宜春市"},"local":"宜春市"},"361000":{"names":{"en":"Fuzhou","zh-Hans":"抚州市（江西省）"},"local":"抚州市（江西省）"},"361100":{"names":{"en":"Shangrao","zh-Hans":"上饶市"},"local":"上饶市"},"370100":{"names":{"en":"Jinan","zh-Hans":"济南市"},"local":"济南市"},"370200":{"names":{"en":"Qingdao","zh-Hans":"青岛市"},"local":"青岛市"},"370300":{"names":{"en":"Zibo","zh-Hans":"淄博市"},"local":"淄博市"},"370400":{"names":{"en":"Zaozhuang","zh-Hans":"枣庄市"},"local":"枣庄市"},"370500":{"names":{"en":"Dongying","zh-Hans":"东营市"},"local":"东营市"},"370600":{"names":{"en":"Yantai","zh-Hans":"烟台市"},"local":"烟台市"},"370700":{"names":{"en":"Weifang","zh-Hans":"潍坊市"},"local":"潍坊市"},"370800":{"names":{"en":"Jining","zh-Hans":"济宁市"},"local":"济宁市"},"370900":{"names":{"en":"Tai'an","zh-Hans":"泰安市"},"local":"泰安市"},"371000":{"names":{"en":"Weihai","zh-Hans":"威海市"},"local":"威海市"},"371100":{"names":{"en":"Rizhao","zh-Hans":"日照市"},"local":"日照市"},"371300":{"names":{"en":"Linyi","zh-Hans":"临沂市"},"local":"临沂市"},"371400":{"names":{"en":"Dezhou","zh-Hans":"德州市"},"local":"德州市"},"371500":{"names":{"en":"Liaocheng","zh-Hans":"聊城市"},"local":"聊城市"},"371600":{"names":{"en":"Binzhou","zh-Hans":"滨州市"},"local":"滨州市"},"371700":{"names":{"en":"Heze","zh-Hans":"菏泽市"},"local":"菏泽市"},"410100":{"names":{"en":"Zhengzhou","zh-Hans":"郑州市"},"local":"郑州市"},"410200":{"names":{"en":"Kaifeng","zh-Hans":"开封市"},"local":"开封市"},"410300":{"names":{"en":"Luoyang","zh-Hans":"洛阳市"},"local":"洛阳市"},"410400":{"names":{"en":"Pingdingshan","zh-Hans":"平顶山市"},"local":"平顶山市"},"410500":{"names":{"en":"Anyang","zh-Hans":"安阳市"},"local":"安阳市"},"410700":{"names":{"en":"Xinxiang","zh-Hans":"新乡市"},"local":"新乡市"},"410800":{"names":{"en":"Jiaozuo","zh-Hans":"焦作市"},"local":"焦作市"},"410900":{"names":{"en":"Puyang","zh-Hans":"濮阳市"},"local":"濮阳市"},"411000":{"names":{"en":"Xuchang","zh-Hans":"许昌市"},"local":"许昌市"},"411100":{"names":{"en":"Luohe","zh-Hans":"漯河市"},"local":"漯河市"},"411200":{"names":{"en":"Sanmenxia","zh-Hans":"三门峡市"},"local":"三门峡市"},"411300":{"names":{"en":"Nanyang","zh-Hans":"南阳市"},"local":"南阳市"},"411400":{"names":{"en":"Shangqiu","zh-Hans":"商丘市"},"local":"商丘市"},"411500":{"names":{"en":"Xinyang","zh-Hans":"信阳市"},"local":"信阳市"},"411600":{"names":{"en":"Zhoukou","zh-Hans":"周口市"},"local":"周口市"},"411700":{"names":{"en":"Zhumadian","zh-Hans":"驻马店市"},"local":"驻马店市"},"420100":{"names":{"en":"Wuhan","zh-Hans":"武汉市"},"local":"武汉市"},"420200":{"names":{"en":"Huangshi","zh-Hans":"黄石市"},"local":"黄石市"},"420300":{"names":{"en":"Shiyan","zh-Hans":"十堰市"},"local":"十堰市"},"420500":{"names":{"en":"Yichang","zh-Hans":"宜昌市"},"local":"宜昌市"},"420600":{"names":{"en":"Xiangyang","zh-Hans":"襄阳市"},"local":"襄阳市"},"420800":{"names":{"en":"Jingmen","zh-Hans":"荆门市"},"local":"荆门市"},"420900":{"names":{"en":"Xiaogan","zh-Hans":"孝感市"},"local":"孝感市"},"421000":{"names":{"en":"Jingzhou","zh-Hans":"荆州市"},"local":"荆州市"},"421100":{"names":{"en":"Huanggang","zh-Hans":"黄冈市"},"local":"黄冈市"},"421200":{"names":{"en":"Xianning","zh-Hans":"咸宁市"},"local":"咸宁市"},"421300":{"names":{"en":"Suizhou","zh-Hans":"随州市"},"local":"随州市"},"422800":{"names":{"en":"Enshi Tujia and Miao Autonomous Prefecture","zh-Hans":"恩施土家族苗族自治州"},"local":"恩施土家族苗族自治州","seats":{"zh-Hans":"恩施"}},"430100":{"names":{"en":"Changsha","zh-Hans":"长沙市"},"local":"长沙市"},"430200":{"names":{"en":"Zhuzhou","zh-Hans":"株洲市"},"local":"株洲市"},"430300":{"names":{"en":"Xiangtan","zh-Hans":"湘潭市"},"local":"湘潭市"},"430400":{"names":{"en":"Hengyang","zh-Hans":"衡阳市"},"local":"衡阳市"},"430500":{"names":{"en":"Shaoyang","zh-Hans":"邵阳市"},"local":"邵阳市"},"430600":{"names":{"en":"Yueyang","zh-Hans":"岳阳市"},"local":"岳阳市"},"430700":{"names":{"en":"Changde","zh-Hans":"常德市"},"local":"常德市"},"430900":{"names":{"en":"Yiyang","zh-Hans":"益阳市"},"local":"益阳市"},"431000":{"names":{"en":"Chenzhou","zh-Hans":"郴州市"},"local":"郴州市"},"431100":{"names":{"en":"Yongzhou","zh-Hans":"永州市"},"local":"永州市"},"431200":{"names":{"en":"Huaihua","zh-Hans":"怀化市"},"local":"怀化市"},"431300":{"names":{"en":"Loudi","zh-Hans":"娄底市"},"local":"娄底市"},"433100":{"names":{"en":"Xiangxi Tujia and Miao Autonomous Prefecture","zh-Hans":"湘西土家族苗族自治州"},"local":"湘西土家族苗族自治州","seats":{"zh-Hans":"吉首"}},"440100":{"names":{"en":"Guangzhou","zh-Hans":"广州市"},"local":"广州市"},"440200":{"names":{"en":"Shaoguan","zh-Hans":"韶关市"},"local":"韶关市"},"440300":{"names":{"en":"Shenzhen","zh-Hans":"深圳市"},"local":"深圳市"},"440400":{"names":{"en":"Zhuhai","zh-Hans":"珠海市"},"local":"珠海市"},"440500":{"names":{"en":"Shantou","zh-Hans":"汕头市"},"local":"汕头市"},"440600":{"names":{"en":"Foshan","zh-Hans":"佛山市"},"local":"佛山市"},"440700":{"names":{"en":"Jiangmen","zh-Hans":"江门市"},"local":"江门市"},"440800":{"names":{"en":"Zhanjiang","zh-Hans":"湛江市"},"local":"湛江市"},"440900":{"names":{"en":"Maoming","zh-Hans":"茂名市"},"local":"茂名市"},"441200":{"names":{"en":"Zhaoqing","zh-Hans":"肇庆市"},"local":"肇庆市"},"441300":{"names":{"en":"Huizhou","zh-Hans":"惠州市"},"local":"惠州市"},"441400":{"names":{"en":"Meizhou","zh-Hans":"梅州市"},"local":"梅州市"},"441500":{"names":{"en":"Shanwei","zh-Hans":"汕尾市"},"local":"汕尾市"},"441600":{"names":{"en":"Heyuan","zh-Hans":"河源市"},"local":"河源市"},"441700":{"names":{"en":"Yangjiang","zh-Hans":"阳江市"},"local":"阳江市"},"441800":{"names":{"en":"Qingyuan","zh-Hans":"清远市"},"local":"清远市"},"441900":{"names":{"en":"Dongguan","zh-Hans":"东莞市"},"local":"东莞市"},"442000":{"names":{"en":"Zhongshan","zh-Hans":"中山市"},"local":"中山市"},"445100":{"names":{"en":"Chaozhou","zh-Hans":"潮州市"},"local":"潮州市"},"445200":{"names":{"en":"Jieyang","zh-Hans":"揭阳市"},"local":"揭阳市"},"445300":{"names":{"en":"Yunfu","zh-Hans":"云浮市"},"local":"云浮市"},"450100":{"names":{"en":"Nanning","zh-Hans":"南宁市"},"local":"南宁市"},"450200":{"names":{"en":"Liuzhou","zh-Hans":"柳州市"},"local":"柳州市"},"450300":{"names":{"en":"Guilin","zh-Hans":"桂林市"},"local":"桂林市"},"450400":{"names":{"en":"Wuzhou","zh-Hans":"梧州市"},"local":"梧州市"},"450700":{"names":{"en":"Qinzhou","zh-Hans":"钦州市"},"local":"钦州市"},"450800":{"names":{"en":"Guigang","zh-Hans":"贵港市"},"local":"贵港市"},"450900":{"names":{"en":"Yulin","zh-Hans":"玉林市（广西壮族自治区）"},"local":"玉林市（广西壮族自治区）"},"451000":{"names":{"en":"Baise","zh-Hans":"百色市"},"local":"百色市"},"451200":{"names":{"en":"Hechi","zh-Hans":"河池市"},"local":"河池市"},"451300":{"names":{"en":"Laibin","zh-Hans":"来宾市"},"local":"来宾市"},"460100":{"names":{"en":"Haikou","zh-Hans":"海口市"},"local":"海口市"},"500000":{"names":{"en":"Chongqing","zh-Hans":"重庆市"},"local":"重庆市"},"510100":{"names":{"en":"Chengdu","zh-Hans":"成都市"},"local":"成都市"},"510300":{"names":{"en":"Zigong","zh-Hans":"自贡市"},"local":"自贡市"},"510500":{"names":{"en":"Luzhou","zh-Hans":"泸州市"},"local":"泸州市"},"510600":{"names":{"en":"Deyang","zh-Hans":"德阳市"},"local":"德阳市"},"510700":{"names":{"en":"Mianyang","zh-Hans":"绵阳市"},"local":"绵阳市"},"510800":{"names":{"en":"Guangyuan","zh-Hans":"广元市"},"local":"广元市"},"510900":{"names":{"en":"Suining","zh-Hans":"遂宁市"},"local":"遂宁市"},"511000":{"names":{"en":"Neijiang","zh-Hans":"内江市"},"local":"内江市"},"511100":{"names":{"en":"Leshan","zh-Hans":"乐山市"},"local":"乐山市"},"511300":{"names":{"en":"Nanchong","zh-Hans":"南充市"},"local":"南充市"},"511400":{"names":{"en":"Meishan","zh-Hans":"眉山市"},"local":"眉山市"},"511500":{"names":{"en":"Yibin","zh-Hans":"宜宾市"},"local":"宜宾市"},"511600":{"names":{"en":"Guang'an","zh-Hans":"广安市"},"local":"广安市"},"511700":{"names":{"en":"Dazhou","zh-Hans":"达州市"},"local":"达州市"},"511900":{"names":{"en":"Bazhong","zh-Hans":"巴中市"},"local":"巴中市"},"513400":{"names":{"en":"Liangshan Yi Autonomous Prefecture","zh-Hans":"凉山彝族自治州"},"local":"凉山彝族自治州","seats":{"zh-Hans":"西昌"}},"520100":{"names":{"en":"Guiyang","zh-Hans":"贵阳市"},"local":"贵阳市"},"520200":{"names":{"en":"Liupanshui","zh-Hans":"六盘水市"},"local":"六盘水市"},"520300":{"names":{"en":"Zunyi","zh-Hans":"遵义市"},"local":"遵义市"},"520400":{"names":{"en":"Anshun","zh-Hans":"安顺市"},"local":"安顺市"},"520500":{"names":{"en":"Bijie","zh-Hans":"毕节市"},"local":"毕节市"},"520600":{"names":{"en":"Tongren","zh-Hans":"铜仁市"},"local":"铜仁市"},"522300":{"names":{"en":"Qianxinan Bouyei and Miao Autonomous Prefecture","zh-Hans":"黔西南布依族苗族自治州"},"local":"黔西南布依族苗族自治州","seats":{"zh-Hans":"兴义"}},"522600":{"names":{"en":"Qiandongnan Miao and Dong Autonomous Prefecture","zh-Hans":"黔东南苗族侗族自治州"},"local":"黔东南苗族侗族自治州","seats":{"zh-Hans":"凯里"}},"522700":{"names":{"en":"Qiannan Bouyei and Miao Autonomous Prefecture","zh-Hans":"黔南布依族苗族自治州"},"local":"黔南布依族苗族自治州","seats":{"zh-Hans":"都匀"}},"530100":{"names":{"en":"Kunming","zh-Hans":"昆明市"},"local":"昆明市","seats":{"zh-Hans":"昆明市呈贡区"}},"530300":{"names":{"en":"Qujing","zh-Hans":"曲靖市"},"local":"曲靖市"},"530400":{"names":{"en":"Yuxi","zh-Hans":"玉溪市"},"local":"玉溪市"},"530600":{"names":{"en":"Zhaotong","zh-Hans":"昭通市"},"local":"昭通市"},"532300":{"names":{"en":"Chuxiong Yi Autonomous Prefecture","zh-Hans":"楚雄彝族自治州"},"local":"楚雄彝族自治州","seats":{"zh-Hans":"楚雄"}},"532500":{"names":{"en":"Honghe Hani and Yi Autonomous Prefecture","zh-Hans":"红河哈尼族彝族自治州"},"local":"红河哈尼族彝族自治州","seats":{"zh-Hans":"蒙自"}},"532600":{"names":{"en":"Wenshan Zhuang and Miao Autonomous Prefecture","zh-Hans":"文山壮族苗族自治州"},"local":"文山壮族苗族自治州","seats":{"zh-Hans":"文山"}},"532900":{"names":{"en":"Dali Bai Autonomous Prefecture","zh-Hans":"大理白族自治州"},"local":"大理白族自治州","seats":{"zh-Hans":"大理市下关城区"}},"610100":{"names":{"en":"Xi'an","zh-Hans":"西安市"},"local":"西安市"},"610300":{"names":{"en":"Baoji","zh-Hans":"宝鸡市"},"local":"宝鸡市"},"610400":{"names":{"en":"Xianyang","zh-Hans":"咸阳市"},"local":"咸阳市"},"610500":{"names":{"en":"Weinan","zh-Hans":"渭南市"},"local":"渭南市"},"610600":{"names":{"en":"Yan'an","zh-Hans":"延安市"},"local":"延安市"},"610700":{"names":{"en":"Hanzhong","zh-Hans":"汉中市"},"local":"汉中市"},"610800":{"names":{"en":"Yulin","zh-Hans":"榆林市（陕西省）"},"local":"榆林市（陕西省）"},"610900":{"names":{"en":"Ankang","zh-Hans":"安康市"},"local":"安康市"},"620100":{"names":{"en":"Lanzhou","zh-Hans":"兰州市"},"local":"兰州市"},"620500":{"names":{"en":"Tianshui","zh-Hans":"天水市"},"local":"天水市"},"630100":{"names":{"en":"Xining","zh-Hans":"西宁市"},"local":"西宁市"},"640100":{"names":{"en":"Yinchuan","zh-Hans":"银川市"},"local":"银川市"},"650100":{"names":{"en":"Ürümqi","zh-Hans":"乌鲁木齐市"},"local":"乌鲁木齐市"},"652300":{"names":{"en":"Changji Hui Autonomous Prefecture","zh-Hans":"昌吉回族自治州"},"local":"昌吉回族自治州","seats":{"zh-Hans":"昌吉"}},"652900":{"names":{"en":"Aksu Prefecture","zh-Hans":"阿克苏地区"},"local":"阿克苏地区","seats":{"zh-Hans":"阿克苏"}},"653100":{"names":{"en":"Kashgar Prefecture","zh-Hans":"喀什地区"},"local":"喀什地区","seats":{"zh-Hans":"喀什"}},"654000":{"names":{"en":"Ili Kazakh Autonomous Prefecture","zh-Hans":"伊犁哈萨克自治州"},"local":"伊犁哈萨克自治州","seats":{"zh-Hans":"伊宁"}}},"provinces":{"Anhui":{"en":"Anhui","es":"Anhui","zh-Hans":"安徽"},"Beijing":{"en":"Beijing","es":"Pekín","zh-Hans":"北京"},"Chongqing":{"en":"Chongqing","es":"Chongqing","zh-Hans":"重庆"},"Fujian":{"en":"Fujian","es":"Fujian","zh-Hans":"福建"},"Gansu":{"en":"Gansu","es":"Gansu","zh-Hans":"甘肃"},"Guangdong":{"en":"Guangdong","es":"Guangdong","zh-Hans":"广东"},"Guangxi":{"en":"Guangxi","es":"Guangxi","zh-Hans":"广西"},"Guizhou":{"en":"Guizhou","es":"Guizhou","zh-Hans":"贵州"},"Hainan":{"en":"Hainan","es":"Hainan","zh-Hans":"海南"},"Hebei":{"en":"Hebei","es":"Hebei","zh-Hans":"河北"},"Heilongjiang":{"en":"Heilongjiang","es":"Heilongjiang","zh-Hans":"黑龙江"},"Henan":{"en":"Henan","es":"Henan","zh-Hans":"河南"},"Hubei":{"en":"Hubei","es":"Hubei","zh-Hans":"湖北"},"Hunan":{"en":"Hunan","es":"Hunan","zh-Hans":"湖南"},"Inner Mongolia":{"en":"Inner Mongolia","es":"Mongolia Interior","zh-Hans":"内蒙古"},"Jiangsu":{"en":"Jiangsu","es":"Jiangsu","zh-Hans":"江苏"},"Jiangxi":{"en":"Jiangxi","es":"Jiangxi","zh-Hans":"江西"},"Jilin":{"en":"Jilin","es":"Jilin","zh-Hans":"吉林"},"Liaoning":{"en":"Liaoning","es":"Liaoning","zh-Hans":"辽宁"},"Ningxia":{"en":"Ningxia","es":"Ningxia","zh-Hans":"宁夏"},"Qinghai":{"en":"Qinghai","es":"Qinghai","zh-Hans":"青海"},"Shaanxi":{"en":"Shaanxi","es":"Shaanxi","zh-Hans":"陕西"},"Shandong":{"en":"Shandong","es":"Shandong","zh-Hans":"山东"},"Shanghai":{"en":"Shanghai","es":"Shanghái","zh-Hans":"上海"},"Shanxi":{"en":"Shanxi","es":"Shanxi","zh-Hans":"山西"},"Sichuan":{"en":"Sichuan","es":"Sichuan","zh-Hans":"四川"},"Tianjin":{"en":"Tianjin","es":"Tianjin","zh-Hans":"天津"},"Xinjiang":{"en":"Xinjiang","es":"Xinjiang","zh-Hans":"新疆"},"Yunnan":{"en":"Yunnan","es":"Yunnan","zh-Hans":"云南"},"Zhejiang":{"en":"Zhejiang","es":"Zhejiang","zh-Hans":"浙江"}}}
;
"use strict";
const locale = document.documentElement.lang;
const messages = JSON.parse(document.getElementById("locale-messages").textContent);
const projectRoot = new URL(document.documentElement.dataset.root, document.baseURI);
const asset = path => new URL(path, projectRoot).href;
const fallbackLocales = [locale, ...(document.documentElement.dataset.localeFallback || "").split(" "), "en"].filter(Boolean);
function localized(labels, fallback = "") {
  for (const code of fallbackLocales) {
    if (labels?.[code]) return labels[code];
  }
  return fallback;
}
function tr(key, values = {}) {
  return messages[key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
}
const plural = new Intl.PluralRules(locale);
function trCount(key, count) {
  const form = key + "." + plural.select(count);
  return tr(Object.hasOwn(messages, form) ? form : key + ".other", {n:count});
}
const numberFormats = new Map();
function decimal(value, digits) {
  if (!numberFormats.has(digits)) {
    numberFormats.set(digits, new Intl.NumberFormat(locale, {minimumFractionDigits:digits, maximumFractionDigits:digits, useGrouping:false}));
  }
  return numberFormats.get(digits).format(Number(value));
}
const percentFormat = new Intl.NumberFormat(locale, {style:"percent", minimumFractionDigits:1, maximumFractionDigits:1, useGrouping:false});
const percent = value => percentFormat.format(Number(value));
const fold = value => value.normalize("NFKD").replace(/\p{Mark}/gu, "").toLowerCase();
let places;
function loadPlaces() {
  places = webPlaces;
  return places;
}
function countryName(row) { return localized(places.countries[row.iso3], row.country_or_area); }
function provinceName(row) { return localized(places.provinces[row.province], row.province || ""); }
function cityName(row) { return localized(places.cities[row.city_id]?.names, row.city); }
function areaName(row) {
  if (row.climate_area === row.city) return cityName(row);
  return localized(places.cities[row.city_id]?.seats, row.climate_area);
}
const searchById = new Map();
function searchablePlace(row) {
  if (!searchById.has(row.city_id)) {
    const place = places.cities[row.city_id];
    const names = [row.city, row.iso3, row.climate_area, row.province, row.country_or_area,
      ...Object.values(places.countries[row.iso3] || {}), ...Object.values(places.provinces[row.province] || {}), ...Object.values(place?.names || {}), place?.local, ...Object.values(place?.seats || {})];
    searchById.set(row.city_id, fold(names.filter(Boolean).join(" ")));
  }
  return searchById.get(row.city_id);
}
// Every ranking uses the same case- and accent-insensitive, all-terms search.
let lastQuery, searchTerms;
function matchesSearch(index, query) {
  if (lastQuery !== query) {
    lastQuery = query;
    searchTerms = fold(query.trim()).split(/\s+/u).filter(Boolean);
  }
  return searchTerms.every(term => index.includes(term));
}
// Selections are local to the tab and common to all languages and ranking pages.
const selectionKey = "compare-cities-v1:" + projectRoot.pathname;
function readComparison(roster) {
  try {
    const ids = JSON.parse(sessionStorage.getItem(selectionKey) || "[]");
    if (Array.isArray(ids)) return new Set(ids.filter(id => typeof id === "string" && Object.hasOwn(roster,id)));
  } catch { /* Storage may be unavailable. The page still works in memory. */ }
  return new Set();
}
function storeComparison(ids) {
  try {
    if (ids.size) sessionStorage.setItem(selectionKey, JSON.stringify([...ids]));
    else sessionStorage.removeItem(selectionKey);
  } catch { /* The comparison link contains the selection even without storage. */ }
}
function guideDestination(base, ids) {
  const target = new URL(base);
  for (const key of ["city","city2","cities","choose"]) target.searchParams.delete(key);
  if (ids.length > 2) target.searchParams.set("cities", ids.join(","));
  else if (ids.length) {
    target.searchParams.set("city", ids[0]);
    if (ids[1]) target.searchParams.set("city2", ids[1]);
  } else target.searchParams.set("choose", "1");
  target.hash = "ranking-guide";
  return target;
}
function focusResults() {
  const table = document.getElementById("rows")?.closest("table");
  if (!table) return;
  table.tabIndex = -1;
  table.focus({preventScroll:true});
  table.scrollIntoView({block:"start", inline:"nearest", behavior:"instant"});
}
function updateLanguageLinks() {
  for (const link of document.querySelectorAll("[data-language],[data-annual-switch],[data-preserve-filter]")) {
    const target = new URL(link.href);
    if (link.hasAttribute("data-preserve-filter")) {
      const current = new URLSearchParams(location.search);
      target.search = "";
      for (const k of ["country", "q", "layout"]) {
        const val = current.get(k);
        if (val) target.searchParams.set(k, val);
      }
      target.hash = "";
      link.href = target.href;
      continue;
    }
    target.search = location.search;
    if (link.dataset.annualSwitch === "thermal") {
      target.hash = "rankings";
      link.href = target.href;
      continue;
    }
    if (link.hasAttribute("data-annual-switch") && !link.hasAttribute("aria-current")) {
      target.searchParams.delete("page");
      const mode = target.searchParams.get("profile");
      const wholeDay = mode === "comfort-travel" || mode === "comfort-relocation";
      if (link.dataset.annualSwitch !== "outdoor" || !wholeDay) {
        for (const k of ["profile", "month", "time", "rain"]) target.searchParams.delete(k);
      }
      if (link.dataset.annualSwitch === "relocation") {
        target.searchParams.set("profile", wholeDay ? "comfort-relocation" : "relocation");
      } else if (link.dataset.annualSwitch === "outdoor" && wholeDay) {
        target.searchParams.set("profile", "comfort-travel");
      }
      if (link.dataset.annualSwitch !== "custom") {
        for (const k of ["unit", "display", "low", "high", "start", "end", "slope", "cw", "hw", "years", "environment", "duration"]) target.searchParams.delete(k);
      }
    }
    target.hash = location.hash;
    link.href = target.href;
  }
}
function saveState(url) {
  history.replaceState(null, "", url);
  updateLanguageLinks();
}
updateLanguageLinks();
window.addEventListener("hashchange", updateLanguageLinks);
window.addEventListener("pageshow", updateLanguageLinks);
;
/* The guide is annual, so only city IDs follow the reader across ranking views.
   A filter, page or scoring change never changes the checked cities. */
const compareRows = (() => {
  const get = key => document.getElementById("compare-" + key);
  const bar = get("bar"), list = get("list"), toggle = get("toggle"), open = get("open");
  const topLink = document.querySelector(".intro .guide-link, .hero .guide-link");
  const base = topLink.href, linkText = topLink.textContent;
  const roster = webPlaces.cities;
  let selected = readComparison(roster);
  let defaultId = null;
  const name = id => localized(roster[id]?.names, id);

  // Detail panels are always about the clicked city, even when the main link
  // is showing a different selection.
  function cityLink(row) {
    const link = document.createElement("a");
    link.className = "guide-link";
    link.textContent = linkText;
    link.href = guideDestination(base, [row.city_id]).href;
    link.title = tr("guideFor", {city:cityName(row)});
    link.setAttribute("aria-label",link.title);
    return link;
  }

  function updateLink(id) {
    defaultId = id || null;
    const ids = selected.size ? [...selected] : defaultId ? [defaultId] : [];
    topLink.href = guideDestination(base,ids).href;
    topLink.textContent = selected.size ? linkText + " (" + selected.size + ")" : linkText;
    if (ids.length === 1) {
      topLink.title = tr("guideFor", {city:name(ids[0])});
      topLink.setAttribute("aria-label",topLink.title);
    } else {
      topLink.removeAttribute("title");
      topLink.removeAttribute("aria-label");
    }
    if (selected.size) open.href = topLink.href;
    else open.removeAttribute("href");
  }

  function attach(cell, row) {
    const id = String(row.city_id);
    const label = document.createElement("label");
    label.className = "compare-pick";
    label.title = tr("compare.pick", {city:cityName(row)});
    const check = document.createElement("input");
    check.type = "checkbox";
    check.className = "compare-check";
    check.value = id;
    check.autocomplete = "off";
    check.checked = selected.has(id);
    check.setAttribute("aria-label",label.title);
    cell.parentElement.classList.toggle("is-picked", check.checked);
    label.append(check);
    cell.prepend(label);
  }

  function showList(visible) {
    list.hidden = !visible;
    toggle.setAttribute("aria-expanded",String(visible));
    list.replaceChildren();
    if (!visible) return;
    const names = new Set(), duplicates = new Set();
    for (const id of selected) {
      const city = name(id);
      if (names.has(city)) duplicates.add(city);
      names.add(city);
    }
    for (const id of selected) {
      const city = duplicates.has(name(id)) ? name(id) + " · " + id : name(id);
      const remove = document.createElement("button");
      remove.type = "button";
      remove.dataset.remove = id;
      remove.textContent = city;
      remove.title = tr("compare.remove",{city});
      remove.setAttribute("aria-label",remove.title);
      const cross = document.createElement("span");
      cross.textContent = "×";
      remove.append(cross);
      list.append(remove);
    }
  }

  function render() {
    for (const box of document.querySelectorAll("#rows .compare-check")) {
      box.checked = selected.has(box.value);
      box.closest("tr").classList.toggle("is-picked", box.checked);
    }
    updateLink(defaultId);
    bar.hidden = !selected.size;
    document.documentElement.classList.toggle("comparing", !!selected.size);
    showList(!!selected.size && !list.hidden);
    if (selected.size) {
      const count = trCount("compare.selected",selected.size);
      toggle.title = tr("compare.show");
      toggle.setAttribute("aria-label",count + " · " + toggle.title);
      get("count").textContent = count;
      const summary = [...selected].slice(0,4).map(name).join(" · ");
      get("preview").textContent = summary + (selected.size > 4 ? " …" : "");
    }
  }

  function commit() {
    storeComparison(selected);
    render();
  }
  document.getElementById("rows").addEventListener("change", event => {
    const box = event.target;
    if (!box.matches(".compare-check")) return;
    if (box.checked) selected.add(box.value);
    else selected.delete(box.value);
    commit();
    if (!bar.hidden) {
      const overlap = box.getBoundingClientRect().bottom + 8 - bar.getBoundingClientRect().top;
      if (overlap > 0) window.scrollBy({top:overlap,behavior:"instant"});
    }
  });
  toggle.onclick = () => {
    showList(list.hidden);
    if (!list.hidden) list.firstElementChild?.focus({preventScroll:true});
  };
  function focusRanking() {
    (document.querySelector("#rows .compare-check") || document.querySelector("#search, #query"))?.focus({preventScroll:true});
  }
  get("clear").onclick = () => {
    selected.clear();
    commit();
    focusRanking();
  };
  list.onclick = event => {
    const chip = event.target.closest("button[data-remove]");
    if (!chip) return;
    const index = [...list.children].indexOf(chip);
    selected.delete(chip.dataset.remove);
    commit();
    if (!selected.size) focusRanking();
    else (list.children[index] || list.lastElementChild).focus({preventScroll:true});
  };
  document.addEventListener("click", event => {
    // Removing a chip rebuilds the list before the click reaches document.
    if (!list.hidden && !event.composedPath().includes(bar)) showList(false);
  });
  bar.addEventListener("keydown", event => {
    if (event.key === "Escape" && !list.hidden) {
      showList(false);
      toggle.focus({preventScroll:true});
    }
  });
  window.addEventListener("pageshow", event => {
    if (event.persisted) selected = readComparison(roster);
    render();
  });
  render();
  return {attach, updateLink, cityLink};
})();

function updateGuideCity(cityId) {
  compareRows.updateLink(cityId);
}
;
"use strict";

// The table owns the selection, pagination and ranks. The graphic only lays out its rows.
const rankingGraphic = (() => {
  const panel = document.getElementById("ranking-graphic");
  if (!panel) return {};
  const kind = panel.dataset.kind;
  const el = id => document.getElementById(id);
  const pick = id => el(id).selectedOptions[0].textContent;
  const colors = {paper:"#f7f4ea", ink:"#16382f", muted:"#50655c", line:"#c8cfc1",
    cold:"#81b6e1", coldLine:"#47769b", middle:"#135746", hot:"#b8522f", gold:"#ebc77d", light:"#fffdf7"};
  const fonts = '"Segoe UI", "Noto Sans", "Microsoft YaHei", sans-serif';
  const serif = 'Georgia, "Noto Serif SC", "Songti SC", serif';
  const editions = {annual:"1.1.0",li13:"1.5.0",custom:"1.5.1",monthly:"1.2.0",seasonal:"1.3.0",night:"1.4.0"};
  let flags, flagsTask, coldPattern;
  async function loadFlagAtlas() {
    const response = await fetch(asset("site/flags/v7.6.0/atlas.json"));
    if (!response.ok) return;
    const {codes, width, height, columns, png} = await response.json();
    const image = new Image();
    image.src = png;
    await image.decode();
    flags = {image, width, height, columns, index:new Map(codes.map((code,i)=>[code,i]))};
    document.documentElement.style.setProperty("--place-flag-sheet",'url("'+png+'")');
  }
  function loadFlagsAfterPaint() {
    // The ranking text and bars can paint before the optional atlas competes for bandwidth.
    if (!flagsTask) flagsTask = new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 0)))
      .then(loadFlagAtlas).catch(() => {});
    return flagsTask;
  }
  function coldFill(ctx) {
    if (coldPattern) return coldPattern;
    const tile = document.createElement("canvas");
    tile.width = tile.height = 9;
    const brush = tile.getContext("2d");
    brush.fillStyle = colors.cold;
    brush.fillRect(0, 0, 9, 9);
    brush.strokeStyle = colors.coldLine;
    brush.lineWidth = 1.5;
    brush.beginPath();
    for (const x of [-9, 0, 9]) {
      brush.moveTo(x, 9);
      brush.lineTo(x + 9, 0);
    }
    brush.stroke();
    coldPattern = ctx.createPattern(tile, "repeat");
    return coldPattern;
  }
  // The WUP Macao–Zhuhai footprint spans both places. Retain its written statistical group.
  function flagCode(row) { return String(row.city_id)==="11460" ? "" : row.iso3; }
  let pageRows = [], first = 0, matches = 0, groupSize = 689;
  const fmt = (v,n=1) => decimal(v,n);
  const monthName = n => new Intl.DateTimeFormat(locale,{month:"short",timeZone:"UTC"}).format(Date.UTC(2000,n-1,1));
  const rangeName = (a,b) => Number(a) === Number(b) ? monthName(a) : monthName(a)+"–"+monthName(b);
  function score(value) {
    const label = fmt(value,2);
    return Number(value)<100 && label===fmt(100,2) ? "<"+label : label;
  }
  function pct(value) {
    if (value > 0 && value*100 < .05) return "<"+fmt(.1);
    if (value < 1 && value*100 > 99.95) return ">"+fmt(99.9);
    return fmt(value*100);
  }
  function fractions(row) {
    return [Number(row.cold_fraction??row.below_target_fraction),
      Number(row.neutral_fraction??row.target_fraction), Number(row.heat_fraction??row.above_target_fraction)];
  }
  function addPlaceFlag(element,row) {
    const code=flagCode(row);
    if(!code) return;
    const icon=document.createElement("span");
    icon.className="flag-slot";icon.setAttribute("aria-hidden","true");
    element.prepend(icon);
    loadFlagsAfterPaint().then(()=>{
      const index=flags?.index.get(code);
      if(!element.isConnected) return;
      if(index==null) { icon.remove(); return; }
      const columns=flags.columns, rows=Math.ceil(flags.index.size/columns);
      icon.style.backgroundSize=columns*100+"% "+rows*100+"%";
      icon.style.backgroundPosition=(index%columns)/(columns-1)*100+"% "+Math.floor(index/columns)/(rows-1)*100+"%";
      icon.className="place-flag";
    });
  }
  function context() {
    const night = kind === "night", seasonal = kind === "seasonal", sample = pageRows[0];
    const environment = kind === "custom" && sample?.environment;
    let title, period, headline;
    if (kind === "annual" || kind === "li13" || kind === "custom") {
      title = tr(kind === "li13" ? "li.title" : kind === "custom" ? "custom.chartTitle" : "chart.annualTitle");
      period = kind === "custom" && sample && (Number(sample.start_month) !== 1 || Number(sample.end_month) !== 12)
        ? rangeName(sample.start_month, sample.end_month)
        : tr("chart.fullYear");
      headline = tr(kind === "li13" ? "li.chartHeadline" : kind === "custom" ? "custom.chartHeadline" : "chart.annualHeadline");
      if (environment) {
        title = tr("custom.outdoorTitle");
        headline = tr("custom.outdoorHeadline");
      }
    } else if (kind === "monthly") {
      title = tr("chart.monthlyTitle");
      period = pick("month");
      headline = tr("chart.monthlyHeadline", {period});
    } else if (seasonal) {
      title = pick("aim"); period = pick("period")+"  ·  "+pick("profile");
      headline = el("aim").value==="winter_warmth" ? tr("chart.winterHeadline") :
        tr("chart.summerHeadline");
    } else {
      title = tr("chart.nightTitle");
      const mode = el("view").value;
      period = mode === "month" ? pick("month") : mode === "range" ? rangeName(el("start").value,el("end").value) : pick("view");
      headline = tr("chart.nightHeadline");
    }
    const code = el("country").value;
    const scope = code ? countryName(sample) : tr("chart.worldwide");
    const fmtWeight = v => Number(v).toLocaleString(locale);
    const customWeights = kind === "custom" && sample && !environment && (Number(sample.cold_weight) !== 1 || Number(sample.heat_weight) !== 1);
    return {title,headline,period,scope,code,night,seasonal,environment,
      years:kind === "custom" && sample?.years ? sample.years.replace("-", "–") : "2006–2025",
      limits:seasonal ? sample.target_low_c+"–"+sample.target_high_c : kind === "custom" && sample ? sample.target_low_c+"–"+sample.target_high_c : kind === "li13" ? "13–26" : "9–26",
      bandLabel:kind === "custom" && sample ? sample.target_band_label : "",
      bandSlug:kind === "custom" && sample ? sample.band_slug : "",
      steepCold:kind === "custom" && sample && !environment && sample.cold_slope === "steep",
      localMonths:seasonal || (night && el("view").value.startsWith("local-")),
      weights:seasonal || customWeights ? tr("chart.coldLoss")+" ×"+fmtWeight(sample.cold_weight)+" / "+tr("chart.heatLoss")+" ×"+fmtWeight(sample.heat_weight) : ""};
  }
  function paint(canvas, compact=false, count=pageRows.length) {
    if (!pageRows.length) return;
    const info = context(), rows = pageRows.slice(0, compact ? 4 : count);
    const width = compact ? 1200 : 1080, ctx = canvas.getContext("2d");
    function font(size, weight=400, family=fonts) {ctx.font = weight+" "+size+"px "+family;}
    function label(x,y,value,size,color=colors.ink,weight=400,align="left",maxWidth,family=fonts) {
      font(size,weight,family);
      ctx.fillStyle=color; ctx.textAlign=align; ctx.textBaseline="middle";
      if (maxWidth && ctx.measureText(value).width>maxWidth) ctx.fillText(value,x,y,maxWidth);
      else ctx.fillText(value,x,y);
    }
    function wrapped(value,size,width,weight) {
      font(size,weight);
      const result = [];
      let line = "";
      for (const word of Array.from(new Intl.Segmenter(locale,{granularity:"word"}).segment(value),w=>w.segment)) {
        if (line && ctx.measureText(line+word).width>width) {result.push(line.trimEnd());line="";}
        line += line ? word : word.trimStart();
      }
      if (line) result.push(line.trimEnd());
      return result;
    }
    function box(x,y,w,h,color) {ctx.fillStyle=color;ctx.fillRect(x,y,w,h);}
    function flag(code,x,y,w) {
      const index=flags?.index.get(code);
      if(index==null) return 0;
      const {image,width,height,columns}=flags, h=w*height/width;
      ctx.drawImage(image,index%columns*width,Math.floor(index/columns)*height,width,height,x,y-h/2,w,h);
      ctx.strokeStyle="rgba(85,98,92,.45)";ctx.lineWidth=1;ctx.strokeRect(x-.5,y-h/2-.5,w+1,h+1);
      return w+9;
    }
    function rule(x,y,x2,color=colors.line) {box(x,y,x2-x,1,color);}
    function clock(x,y,r) {
      const angle = h => h/24*2*Math.PI-Math.PI/2;
      ctx.lineWidth=5;ctx.strokeStyle="#46645a";ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.stroke();
      ctx.strokeStyle=colors.gold;ctx.lineWidth=9;ctx.beginPath();ctx.arc(x,y,r,angle(info.night?20:7),angle(info.night?26:22));ctx.stroke();
      for(let i=0;i<24;i++) {
        const a=angle(i), outer=r-9, inner=outer-(i%6===0?8:3);
        ctx.strokeStyle="#9ab1a3";ctx.lineWidth=i%6===0?2:1;ctx.beginPath();
        ctx.moveTo(x+inner*Math.cos(a),y+inner*Math.sin(a));ctx.lineTo(x+outer*Math.cos(a),y+outer*Math.sin(a));ctx.stroke();
      }
      for(const h of [0,6,12,18]) {
        const a=angle(h),inner=r*.64;
        label(x+inner*Math.cos(a),y+inner*Math.sin(a),String(h).padStart(2,"0"),r*.22,colors.light,600,"center");
      }
      label(x,y,"24h",r*.32,colors.gold,600,"center");
    }
    // One outer clip keeps tiny categories proportional; segment boundaries use cumulative fractions.
    function strip(x,y,w,h,parts) {
      ctx.save();ctx.beginPath();ctx.roundRect(x,y,w,h,h/2);ctx.clip();
      let left=0, sum=0;
      for (const [i,fraction] of parts.entries()) {
        sum+=fraction;
        const right=i===2?w:Math.round(w*Math.max(0,Math.min(sum,1)));
        box(x+left,y,right-left,h,palette[i]);left=right;
      }
      ctx.restore();
    }
    const outdoor=info.environment;
    const citySize=compact?31:outdoor?33:37, metaSize=compact?21:outdoor?23:25;
    const cityWidth=outdoor ? (compact?375:283) : 405;
    const items=rows.map(r=>{
      const subtitle=info.code ? [] : [countryName(r)];
      if (r.province) {
        const municipality=["Beijing","Chongqing","Shanghai","Tianjin"].includes(r.province) && r.city===r.province;
        if (!municipality) subtitle.push(provinceName(r));
        else if (info.code) subtitle.push(tr("chart.municipality"));
      }
      if (r.iso3==="CHN" && r.climate_area!==r.city) subtitle.push(areaName(r));
      if (info.localMonths) subtitle.push(rangeName(r.start_month,r.end_month));
      const metaWidth=cityWidth-(info.code?0:45);
      const city=wrapped(cityName(r),citySize,cityWidth,600), meta=wrapped(subtitle.join(" · "),metaSize,metaWidth,400);
      return {r,city,meta,parts:outdoor ? null : fractions(r),
        height:compact?74:Math.max(99,city.length*42+meta.length*29+25)};
    });
    const notes=outdoor && !compact ? wrapped(tr("custom.envFactors"),22,width-104,450) : [];
    const notesHeight=notes.length*29;
    const top=compact?245:386, footer=compact?81:168+notesHeight;
    canvas.width=width; canvas.height=compact?630:top+items.reduce((n,i)=>n+i.height,0)+footer;
    const H=canvas.height, edge=compact?46:52, header=compact?165:268, end=width-edge;
    box(0,0,width,H,colors.paper);box(0,0,width,header,colors.ink);
    label(edge,compact?26:39,"GLOBAL CITY THERMAL COMFORT   /   "+info.title,compact?17:22,"#c3d6c7",650,"left",width-320);
    label(end,compact?26:39,info.years || "2006–2025",compact?20:25,colors.light,500,"right");
    rule(edge,compact?46:65,end,"#537568");
    label(edge,compact?87:129,info.headline,compact?48:65,colors.light,700,"left",width-250);
    const scopeY=compact?135:210;
    const scopeOffset=info.code && pageRows.some(flagCode)?flag(info.code,edge,scopeY,compact?36:42):0;
    label(edge+scopeOffset,scopeY,info.scope+"   /   "+info.period,compact?25:32,colors.gold,500,"left",width-245-scopeOffset);
    clock(end-(compact?59:73),compact?103:165,compact?40:59);
    const local=info.code!=="", rankX=edge, nameX=compact?144:148;
    const scoreX=outdoor ? (compact?675:568) : (compact?707:669);
    const barX=outdoor ? (compact?700:591) : (compact?761:710), bw=end-barX;
    const column=outdoor ? bw/outdoorFields.length : 0;
    const countLabel=tr("chart.cities");
    const worldCount=rows[0].worldCount ?? 689, localCount=rows[0].localCount ?? groupSize;
    const sample=local ? info.scope+" "+localCount+"  /  "+tr("chart.world")+" "+worldCount :
      tr("chart.worldwide")+" "+worldCount+" "+countLabel;
    const listing=(first+1)+"–"+(first+rows.length)+" / "+matches;
    const hours=info.night?tr("chart.nightHours"):
      tr("chart.dayHours");
    label(edge,header+(compact?23:32),sample+"    ·    "+hours,compact?21:25,colors.ink,600,"left",width-320);
    const query=(el("search")||el("query")).value.trim();
    const entryLabel=(query ? tr("chart.matchesPrefix") : tr("chart.entriesPrefix"))+" ";
    label(end,header+(compact?23:32),entryLabel+listing,compact?20:24,colors.muted,450,"right",260);
    const legendY=top-(compact?21:27), small=compact?19:23;
    label(rankX,legendY,local?tr("chart.local"):tr("chart.rank"),small,colors.muted,600);
    label(nameX,legendY,tr("chart.cityArea"),small,colors.muted,600);
    label(scoreX,legendY,tr("chart.scoreOutOf100"),small,colors.muted,600,"right",outdoor?130:undefined);
    const palette=outdoor ? [] : [coldFill(ctx),colors.middle,colors.hot];
    function keyedValue(i, y, value, size, weight) {
      font(size,weight);
      const labelWidth=Math.min(ctx.measureText(value).width,bw/3-18);
      const left=barX+bw*(i+.5)/3-(labelWidth+15)/2;
      box(left,y-5,9,10,palette[i]);
      if (i===0) {
        ctx.strokeStyle=colors.coldLine;ctx.lineWidth=1;ctx.strokeRect(left+.5,y-4.5,8,9);
      }
      label(left+15,y,value,size,colors.ink,weight,"left",bw/3-18);
    }
    if (outdoor) {
      outdoorFields.forEach((key,i)=>label(barX+column*(i+.5),legendY,tr("custom."+key),
        compact?18:21,colors.muted,600,"center",column-7));
    } else {
      [tr("chart.cold"),tr("chart.band"),tr("chart.hot")].forEach((name,i)=>keyedValue(i,legendY,name,small,600));
    }
    let y=top;
    for (const [idx,item] of items.entries()) {
      const {r,parts,height,city,meta}=item;
      if(idx%2===0) box(0,y,width,height,"#fffcf4");
      rule(edge,y,end);
      const mid=y+height/2, dataY=compact?mid-6:mid-10;
      const localRank=r.country_rank??r.countryRank??r.localRank;
      const rank=(local?r.graphicLocalTie:r.graphicWorldTie)?"=":"";
      label(rankX,local?mid-8:mid,rank+(local?localRank:r.rank),compact?35:43,colors.ink,400,"left",78,serif);
      if(local) label(rankX,mid+23,tr("chart.worldPrefix")+" "+(r.graphicWorldTie?"=":"")+r.rank,compact?18:20,colors.muted,500,"left",95);
      let cy=compact?mid-13:y+(height-(city.length*42+meta.length*29))/2+20;
      if(compact) {
        label(nameX,meta.length?cy:mid,cityName(r),citySize,colors.ink,650,"left",cityWidth);
        const offset=local?0:flag(flagCode(r),nameX,mid+18,28);
        label(nameX+offset,mid+18,meta.join(" "),metaSize,colors.muted,450,"left",cityWidth-offset);
      } else {
        for(const line of city){label(nameX,cy,line,citySize,colors.ink,650,"left",cityWidth);cy+=42;}
        const offset=local?0:flag(flagCode(r),nameX,cy-5,32);
        for(const line of meta){label(nameX+offset,cy-5,line,metaSize,colors.muted,450,"left",cityWidth-offset);cy+=29;}
      }
      const value=Number(r.comfort_score);
      const nearMax=value<100 && fmt(value,2)===fmt(100,2);
      label(scoreX,nearMax?dataY:mid,score(value),compact?35:40,colors.ink,650,"right",outdoor?130:145);
      if(nearMax) {
        let digits=6;
        while(digits<14 && fmt(value,digits)===fmt(100,digits)) digits++;
        label(scoreX,mid+(compact?22:26),fmt(value,digits),compact?18:21,colors.muted,500,"right",outdoor?130:145);
      }
      if (outdoor) {
        outdoorFields.forEach((key,i)=>{
          const adjustment=r.environment[key];
          const color=key==="base" ? colors.ink : Math.abs(adjustment)<.005 ? colors.muted :
            adjustment>0 ? colors.middle : "#964020";
          label(barX+column*(i+.5),mid,outdoorValue(r.environment,key),compact?24:26,color,550,"center",column-7);
        });
      } else {
        strip(barX,dataY-(compact?9:12),bw,compact?18:25,parts);
        parts.forEach((value,i)=>keyedValue(i,dataY+(compact?23:32),pct(value)+"%",compact?19:24,500));
      }
      y+=height;
    }
    const fy=H-footer;box(0,fy,width,footer,"#e5eadd");
    const valid=tr("chart.validHours");
    const ruleText=tr("chart.ties");
    const bandType=info.seasonal || kind === "li13" || kind === "custom" ? tr("chart.selectedBand") :
      tr(info.night ? "chart.band" : "chart.noStressBand");
    const bandDetail=info.bandLabel
      ? bandType+" "+info.bandLabel+(info.steepCold ? "  ·  "+tr("custom.graphicSteep") : "")
      : bandType+" "+info.limits+" °C"+tr("chart.utci");
    const band=outdoor ? info.bandLabel+"  ·  "+outdoorLabel(outdoor.mask)
      : valid+"  ·  "+bandDetail+(info.weights?"  ·  "+info.weights:"");
    const credit="Global City Thermal Comfort contributors  ·  CC BY 4.0  ·  flag-icons (MIT)";
    if(!compact) {
      label(edge,fy+29,band,25,colors.ink,600,"left",width-2*edge);
      notes.forEach((line,i)=>label(edge,fy+60+i*29,line,22,colors.ink,450,"left",width-2*edge));
      label(edge,fy+63+notesHeight,ruleText,23,colors.ink,450);
      label(edge,fy+103+notesHeight,credit,23,colors.muted,450);
      const route = kind === "li13" ? (locale === "en" ? "" : locale.toLowerCase()+"/")+"li-13/" : kind === "custom" ? (locale === "en" ? "" : locale.toLowerCase()+"/")+"custom/" : "";
      label(edge,fy+139+notesHeight,"lisiqi1983.github.io/global-city-thermal-comfort/"+route,23,colors.muted,450);
    } else {
      label(edge,fy+16,band,19,colors.ink,600,"left",width-2*edge);
      label(edge,fy+39,ruleText,18,colors.ink,450);
      label(edge,fy+63,credit,17,colors.muted);
    }
    const dataEdition = outdoor ? "1.7.0" : editions[kind];
    label(end,compact?fy+63:fy+139,tr("chart.data")+" v"+dataEdition+"  /  "+tr("chart.art")+" "+panel.dataset.artEdition,
      compact?17:21,colors.muted,500,"right");
    canvas.setAttribute("aria-label",info.title+" · "+info.period+" · "+sample+" · "+listing+(outdoor?" · "+band:""));
  }
  const canvas=panel.querySelector("canvas");
  function refresh(rows, start, total, size) {
    pageRows=rows;first=start;matches=total;groupSize=size||689;
    panel.hidden=!rows.length;
    if(panel.open && rows.length) drawWhenReady();
  }
  let awaitingFlags = false;
  async function drawWhenReady() {
    if(!panel.open || !pageRows.length) return;
    paint(canvas);
    if (!flags && !canvas.dataset.flagsReady && !awaitingFlags) {
      awaitingFlags = true;
      await loadFlagsAfterPaint();
      awaitingFlags = false;
      if (panel.open && pageRows.length) paint(canvas);
    }
    if (!awaitingFlags) canvas.dataset.flagsReady = "true";
  }
  panel.addEventListener("toggle",drawWhenReady);
  if(location.hash==="#ranking-graphic") panel.open=true;
  panel.querySelector("button").addEventListener("click",async ()=>{
    await loadFlagsAfterPaint();
    if (!pageRows.length) return;
    paint(canvas);
    const info=context(), filename=["comfort",info.seasonal?el("aim").value:kind,info.bandSlug||"",info.code||"world",info.period,first+1,locale,panel.dataset.artEdition].filter(Boolean).join("-").replace(/[^\p{L}\p{N}.-]+/gu,"-");
    canvas.toBlob(blob=>{
      if(!blob) return;
      const url=URL.createObjectURL(blob), a=document.createElement("a");a.href=url;a.download=filename+".png";a.click();
      setTimeout(()=>URL.revokeObjectURL(url),10000);
    },"image/png");
  });
  function markTies(table) {
    const previousByCountry=new Map();
    let previous;
    for(const row of table) {
      const sameCountry=previousByCountry.get(row.iso3);
      row.graphicWorldTie=!!previous && row.rank===previous.rank;
      row.graphicLocalTie=!!sameCountry && row.rank===sameCountry.rank;
      if(row.graphicWorldTie) previous.graphicWorldTie=true;
      if(row.graphicLocalTie) sameCountry.graphicLocalTie=true;
      previous=row;previousByCountry.set(row.iso3,row);
    }
  }
  return {refresh,paint,markTies,fractions,formatPercent:pct,formatScore:score,addPlaceFlag};
})();
;
"use strict";

const explorerUI = (() => {
  const body = document.body;
  const table = document.querySelector(".ranking-table");
  const narrow = window.matchMedia("(max-width: 760px)");
  const map = document.querySelector(".map-panel");
  if (map) {
    const fitMap = () => { map.open = !narrow.matches; };
    fitMap();
    narrow.addEventListener("change", fitMap);
  }
  document.addEventListener("click", event => {
    for (const menu of document.querySelectorAll(".resources[open],.language-menu[open]")) {
      if (!menu.contains(event.target)) menu.open = false;
    }
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    const menu = event.target.closest(".resources[open],.language-menu[open]");
    if (menu) { menu.open=false; menu.querySelector("summary").focus(); }
  });
  if (!table) return {};
  const toggles = document.querySelectorAll("[data-view]");
  if (body.dataset.page==="seasonal") {
    const filters=document.querySelector(".filters"), switcher=document.createElement("button");
    const advanced=["period","profile"].map(id=>document.getElementById(id).closest("label"));
    for (const label of advanced) label.classList.add("advanced-option");
    switcher.type="button";switcher.className="advanced-switch";
    switcher.textContent=tr("chart.scoringOptions");
    switcher.setAttribute("aria-controls","period profile");
    switcher.setAttribute("aria-expanded","false");
    switcher.onclick=()=>{
      const expanded=filters.classList.toggle("advanced-open");
      switcher.setAttribute("aria-expanded",String(expanded));
    };
    filters.append(switcher);
  }
  function setView(view) {
    body.dataset.layout=view;
    for (const toggle of toggles) toggle.setAttribute("aria-pressed",String(toggle.dataset.view===view));
  }
  const restoreView = () => setView(new URLSearchParams(location.search).get("layout")==="data"?"data":"visual");
  for (const toggle of toggles) toggle.onclick=()=>{
    const view=toggle.dataset.view, url=new URL(location.href);
    if (view==="data") url.searchParams.set("layout","data");
    else url.searchParams.delete("layout");
    setView(view);saveState(url);
  };
  restoreView();
  window.addEventListener("popstate",restoreView);
  const legend=document.querySelector(".exposure-key");
  const limits=legend.querySelector("small") || document.createElement("small");
  legend.append(limits);
  const categories=[...legend.querySelectorAll("span")].map(el=>el.textContent);
  const heading=table.querySelector('th[data-field="exposure"]');
  for (const [key,short] of [["world",tr("chart.global")],["local",tr("chart.local")]]) {
    const th=table.querySelector('th[data-field="'+key+'"]');
    const full=span("long-rank-label",th.textContent), brief=span("short-rank-label",short);
    th.setAttribute("aria-label",th.textContent);
    brief.setAttribute("aria-hidden","true");
    th.replaceChildren(full,brief);
  }
  const headingBand=document.createElement("small");
  const headingKeys=legend.cloneNode(true);
  headingKeys.className="column-key";
  headingKeys.querySelector("small").remove();
  heading.append(headingBand,headingKeys);

  function span(className, value) {
    const el=document.createElement("span");
    el.className=className;
    if (value!=null) el.textContent=value;
    return el;
  }
  function rawContents(cell) {
    const raw=span("raw-value");
    raw.append(...cell.childNodes);
    cell.append(raw);
  }
  function exposure(row) {
    const cell=document.createElement("td");
    cell.dataset.field="exposure";
    const bar=span("exposure-bar"), values=span("exposure-values");
    bar.setAttribute("aria-hidden","true");
    for (const [i,value] of rankingGraphic.fractions(row).entries()) {
      const color=["cold","band","hot"][i];
      const segment=span(color);
      segment.style.flexGrow=value;
      bar.append(segment);
      const unit=span(color);
      unit.append(span("value-name",categories[i]+" "),span("value-number",rankingGraphic.formatPercent(value)+"%"));
      values.append(unit);
    }
    cell.append(bar,values);
    return cell;
  }
  // A hash identifies the city inside this exact ranking, page and set of filters.
  // The details module and data are requested only when a reader opens a city.
  const cityDialog = document.createElement("dialog");
  cityDialog.className = "city-dialog";
  cityDialog.setAttribute("aria-labelledby", "city-dialog-title");
  document.body.append(cityDialog);
  let cityLinks = new Map(), currentCity = "", currentRow = null, returnFocus, cityGeneration = 0;
  function hideCity() {
    if (history.state?.cityDialog === location.hash) {
      history.back();
    } else {
      const url = new URL(location.href);
      url.hash = "";
      saveState(url);
      syncCity();
    }
  }
  cityDialog.addEventListener("cancel", event => { event.preventDefault(); hideCity(); });
  cityDialog.addEventListener("click", event => {
    if (event.target !== cityDialog) return;
    const rect = cityDialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) hideCity();
  });
  let cityTextRequest;
  // The month calendar and the dialog share this file. A failed request can be retried.
  const cityRequests = new Map();
  function cityData(id) {
    if (!cityRequests.has(id)) {
      const pending = fetch(asset("site/city-data/v1.4.4/"+encodeURIComponent(id)+".json"))
        .then(response => {
          if (!response.ok) throw Error("City data unavailable");
          return response.json();
        }).catch(error => { cityRequests.delete(id); throw error; });
      if (cityRequests.size >= 12) cityRequests.delete(cityRequests.keys().next().value);
      cityRequests.set(id, pending);
    }
    return cityRequests.get(id);
  }
  function cityText() {
    if (!cityTextRequest) {
      cityTextRequest = fetch(asset(document.documentElement.dataset.cityCatalog)).then(response => {
        if (!response.ok) throw Error("City text unavailable");
        return response.json();
      }).catch(error => { cityTextRequest = null; throw error; });
    }
    return cityTextRequest;
  }
  function syncCity() {
    const id = /^#city-(\d+)$/.exec(location.hash)?.[1];
    const match = cityLinks.get(id);
    if (!match) {
      const previousId = currentCity;
      currentCity = "";
      currentRow = null;
      cityGeneration++;
      if (cityDialog.open) {
        cityDialog.close();
        requestAnimationFrame(() => (cityLinks.get(previousId)?.link || returnFocus)?.focus({preventScroll:true}));
      }
      return;
    }
    const {row, link} = match;
    if (currentCity === id && currentRow === row && cityDialog.open) return;
    currentCity = id;
    currentRow = row;
    const generation = ++cityGeneration;
    returnFocus = link;
    const title = document.createElement("h2"), close = document.createElement("button");
    title.id = "city-dialog-title";
    title.textContent = cityName(row);
    close.type = "button";
    close.className = "city-close";
    close.textContent = tr("cityClose");
    close.onclick = hideCity;
    const body = document.createElement("div");
    body.setAttribute("aria-live","polite");
    body.setAttribute("aria-busy","true");
    body.textContent = tr("cityLoading");
    const heading = document.createElement("div");
    heading.className = "city-modal-head";
    heading.append(title, close);
    cityDialog.replaceChildren(heading, body);
    if (!cityDialog.open) cityDialog.showModal();
    close.focus({preventScroll:true});
    if (!document.querySelector("link[data-city-style]")) {
      const css = document.createElement("link");
      css.rel = "stylesheet"; css.href = asset("site/city-detail.css?v=rank3");
      css.dataset.cityStyle = ""; css.onerror = () => css.remove();
      document.head.append(css);
    }
    const modulePath = asset(document.documentElement.dataset.cityModule);
    Promise.all([import(modulePath), cityData(id), cityText()]).then(([detail, data, labels]) => {
      if (generation !== cityGeneration) return;
      body.setAttribute("aria-busy","false");
      detail.render(body, row, data, labels);
    }).catch(() => {
      if (generation !== cityGeneration) return;
      body.setAttribute("aria-busy","false");
      const retry = document.createElement("button");
      retry.textContent = tr("retry"); retry.type = "button";
      retry.onclick = () => { currentCity = ""; currentRow = null; syncCity(); };
      body.textContent = tr("cityLoadError")+" ";
      body.append(retry);
    });
  }
  window.addEventListener("hashchange", syncCity);
  function cityLink(cell, row) {
    const old = cell.querySelector(".city,.city-link,b");
    if (!old) return;
    const select = old.onclick;
    const link = document.createElement("a");
    link.className = "city-link";
    link.href = "#city-"+row.city_id;
    link.textContent = cityName(row);
    link.setAttribute("aria-haspopup","dialog");
    link.setAttribute("aria-label",tr("cityOpen",{city:link.textContent}));
    link.onclick = event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      // Retain the monthly calendar selection when enhancing the city button.
      if (select) select();
      history.pushState({cityDialog:link.hash},"",link.hash);
      updateLanguageLinks();
      syncCity();
    };
    old.replaceWith(link);
    cityLinks.set(String(row.city_id),{row,link});
  }

  function present(rows, composition = exposure) {
    cityLinks = new Map();
    const scoped=!!document.getElementById("country").value;
    body.classList.toggle("is-scoped",scoped);
    const sample=rows[0];
    limits.textContent=sample ? (sample.target_band_label || ((sample.target_low_c??9)+"–"+(sample.target_high_c??26)+" °C UTCI")) : "";
    headingBand.textContent=limits.textContent;
    const headers=[...table.tHead.rows[0].cells].filter(h=>!h.hidden && h.dataset.field!=="exposure");
    const rendered=table.tBodies[0].rows;
    for (const [i,row] of rows.entries()) {
      const line=rendered[i], fields={};
      headers.forEach((h,index)=>{
        const cell=line.cells[index], key=h.dataset.field;
        cell.dataset.field=key;
        fields[key]=cell;
      });
      for (const [key, tied, rank] of [["world",row.graphicWorldTie,row.rank],
               ["local",row.graphicLocalTie,row.country_rank??row.countryRank??row.localRank]]) {
        if (!fields[key]) continue;
        rawContents(fields[key]);
        fields[key].append(span("visual-value",(tied?"=":"")+rank));
      }
      cityLink(fields.city,row);
      compareRows.attach(fields.city, row);
      const meta=span("place-meta");
      const labels=scoped?[]:[countryName(row)];
      const province=provinceName(row);
      if (province && row.province!==row.city) labels.push(province);
      if (row.climate_area && row.climate_area!==row.city) labels.push(areaName(row));
      if (fields.months) labels.push(fields.months.textContent);
      meta.textContent=labels.join(" · ");
      if (labels.length) fields.city.append(meta);
      if (!scoped) rankingGraphic.addPlaceFlag(meta,row);
      const num=Number(row.comfort_score);
      rawContents(fields.score);
      const score=span("visual-value",rankingGraphic.formatScore(num));
      let digits=6;
      if (num<100 && decimal(num,2)===decimal(100,2)) {
        while(digits<14 && decimal(num,digits)===decimal(100,digits)) digits++;
        score.append(span("precise-score",decimal(num,digits)));
      }
      fields.score.title = tr("scorePrecision", {score:decimal(num,digits)});
      fields.score.append(score);
      line.append(composition(row));
    }
    syncCity();
    if (scoped && sample) {
      const scope=span("scope-note",document.getElementById("country").selectedOptions[0].textContent+
        " · "+tr("chart.worldwide")+" "+(sample.worldCount ?? 689));
      document.getElementById("summary").append(scope);
      rankingGraphic.addPlaceFlag(scope,sample);
    }
  }
  return {present, cityData};
})();
;
// The source CSV includes quoted names containing commas and doubled quotes.
function records(text, separator) {
  const rows = [];
  let row = [], field = "", quoted = false;
  text = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (char === '"') {
      if (quoted && text[i + 1] === '"') { field += '"'; i++; }
      else quoted = !quoted;
    } else if (!quoted && char === separator) {
      row.push(field); field = "";
    } else if (!quoted && (char === "\r" || char === "\n")) {
      if (char === "\r" && text[i + 1] === "\n") i++;
      row.push(field); rows.push(row); row = []; field = "";
    } else field += char;
  }
  if (quoted) throw Error("Unclosed quoted field");
  if (row.length || field) { row.push(field); rows.push(row); }
  const keys = rows.shift();
  return rows.filter(cells => cells.some(Boolean)).map(cells => {
    if (cells.length !== keys.length) throw Error("Invalid data row");
    return Object.fromEntries(keys.map((key, i) => [key, cells[i]]));
  });
}

async function load(path, separator) {
  const response = await fetch(asset(path));
  if (!response.ok) throw Error("Unable to read " + path);
  return records(await response.text(), separator);
}
;
const analyticsConfig={"goatcounter_code":"lisiqi00","allowed_hosts":["lisiqi1983.github.io"]}
;
(() => {
  "use strict";
  const cfg = typeof analyticsConfig !== "undefined" ? analyticsConfig : null;
  const meta = document.querySelector('meta[name="goatcounter-endpoint"]');
  const code = (cfg && typeof cfg.goatcounter_code === "string" ? cfg.goatcounter_code : "").trim();
  const hosts = cfg && Array.isArray(cfg.allowed_hosts) && cfg.allowed_hosts.length
    ? cfg.allowed_hosts : ["lisiqi1983.github.io"];
  const endpoint = code ? "https://" + code + ".goatcounter.com/count" : (meta ? meta.content.trim() : "");
  if (!endpoint || location.protocol !== "https:" || !hosts.includes(location.hostname)) return;

  const sent = new Set();
  function track(path, title) {
    if (sent.has(path) || !window.goatcounter || typeof window.goatcounter.count !== "function") return;
    sent.add(path);
    window.goatcounter.count({ path, title: title || path, event: true });
  }

  function inject() {
    if (document.querySelector("script[data-goatcounter]")) return;
    const s = document.createElement("script");
    s.async = true;
    s.src = "https://gc.zgo.at/count.js";
    s.setAttribute("data-goatcounter", endpoint);
    document.head.append(s);
  }

  function schedule() {
    const go = () => {
      if (typeof requestIdleCallback === "function") requestIdleCallback(inject, { timeout: 2500 });
      else setTimeout(inject, 0);
    };
    if (document.readyState === "complete") go();
    else window.addEventListener("load", go, { once: true });
  }

  document.addEventListener("click", event => {
    const cityLink = event.target.closest("a.city-link");
    if (cityLink) {
      const m = (cityLink.getAttribute("href") || "").match(/^#city-(\d+)$/);
      if (m) track("event/city-open/" + m[1], "Open city " + m[1]);
      return;
    }
    if (event.target.closest("#ranking-graphic button")) {
      const page = document.body.dataset.page || "story";
      track("event/export-png/" + page, "Export PNG " + page);
      return;
    }
    const dl = event.target.closest("a[download]:not([data-custom-csv])");
    if (dl) {
      const href = (dl.getAttribute("href") || "").split("?")[0].split("#")[0];
      const base = href.split("/").pop();
      if (base) track("event/download/" + base, "Download " + base);
    }
  });

  document.addEventListener("change", event => {
    const sel = event.target.closest("select#country");
    if (sel && sel.value) track("event/filter-country/" + sel.value, "Filter country " + sel.value);
  });

  window.addEventListener("custom:years", event => {
    if (event.detail) track("event/custom-years/" + event.detail, "Custom years " + event.detail);
  });
  window.addEventListener("custom:preset", event => {
    if (event.detail) track("event/custom-preset/" + event.detail, "Custom preset " + event.detail);
  });
  window.addEventListener("custom:share", () => track("event/custom-share", "Custom share link"));
  window.addEventListener("custom:csv", () => track("event/custom-csv", "Custom CSV download"));

  schedule();
})();
