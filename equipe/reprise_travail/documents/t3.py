import draw,render
from draw import text,svg
C={'ui':('#EFE9F7','#6B4E9B'),'inf':('#E4ECF7','#3A5F9B'),'svc':('#E4F3E8','#2E7D4F'),'ai':('#FDF0DC','#C07A12'),'db':('#F1F3F4','#5E6E76'),'mq':('#FCE8DD','#C0562B'),'obs':('#FBE9EC','#B23A55')}
def box(x,y,w,h,t,sub,k,r=9):
    f,s=C[k]; b=f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{r}' fill='{f}' stroke='{s}' stroke-width='1.8'/>"
    n=sub.count('\n')+1 if sub else 0; H=17+n*14.5
    return b+text(x+w/2,y+h/2-H/2+9,t,14.5,weight=700)+(text(x+w/2,y+h/2-H/2+18+n*14.5/2+3,sub,11.5,color='#445A64') if sub else '')
def cyl(x,y,w,h,t,sub=''):
    f,s=C['db']; e=9
    return f"<path d='M{x} {y+e}A{w/2} {e} 0 0 1 {x+w} {y+e}V{y+h-e}A{w/2} {e} 0 0 1 {x} {y+h-e}z' fill='{f}' stroke='{s}' stroke-width='1.8'/><path d='M{x} {y+e}A{w/2} {e} 0 0 0 {x+w} {y+e}' fill='none' stroke='{s}' stroke-width='1.8'/>"+text(x+w/2,y+h/2+(0 if sub else 4),t,13,weight=700)+(text(x+w/2,y+h/2+18,sub,11,color='#445A64') if sub else '')
def ar(p,lab='',lx=None,ly=None,k='sync',anchor='middle',both=False):
    col={'sync':'#16374A','ev':'#C0562B','inf':'#8A9BA5'}[k]; d={'sync':'','ev':"stroke-dasharray='7 4'",'inf':"stroke-dasharray='2 4'"}[k]; m={'sync':'mk_a','ev':'mk_e','inf':'mk_i'}[k]
    s="<polyline points='"+' '.join(f'{x},{y}' for x,y in p)+f"' fill='none' stroke='{col}' stroke-width='1.8' {d} marker-end='url(#{m})' "+(f"marker-start='url(#{m})'" if both else '')+'/>'
    if lab:
        w=max(len(l) for l in lab.split('\n'))*6.1+8; h=15*(lab.count('\n')+1); x0=lx-(w/2 if anchor=='middle' else 4)
        s+=f"<rect x='{x0}' y='{ly-h/2}' width='{w}' height='{h}' fill='#fff' opacity='.92'/>"+text(lx,ly,lab,11.5,anchor,color=col,weight=600)
    return s
def zone(x,y,w,h,t): return f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='12' fill='#FAFCFD' stroke='#B9CBD3' stroke-width='1.4' stroke-dasharray='5 4'/>"+text(x+14,y+16,t,12,'start',color='#5E7682',weight=700)
EXTRA="<defs>"+''.join(f"<marker id='{i}' viewBox='0 0 10 10' refX='9.5' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'><path d='M0 0L10 5L0 10z' fill='{c}'/></marker>" for i,c in(('mk_e','#C0562B'),('mk_i','#8A9BA5')))+"</defs>"
def legend(x,y):
    return ''.join(ar([(x+i*250,y),(x+i*250+46,y)],k=k)+text(x+i*250+54,y,t,12,'start') for i,(k,t) in enumerate((('sync','synchrone (REST, OIDC, SQL, S3)'),('ev','asynchrone (événement)'))))
# ------------------------------------------------ architecture globale
b=EXTRA+zone(250,130,960,96,'ENTRÉE')+zone(30,270,1180,118,'MICROSERVICES MÉTIER')+zone(1245,20,245,368,'INFRASTRUCTURE')+zone(1245,420,245,250,'OBSERVABILITÉ')
b+=box(30,22,250,74,'Utilisateurs','opérateur · radiologue\ndata scientist · administrateur','ui')
b+=box(430,22,300,74,'medvision-web  :5173','React 18 + TypeScript\naffichage, revue et correction des masques','ui')
b+=box(920,150,250,64,'Keycloak 26  :8180','OIDC, rôles, jetons JWT','ui')+box(430,150,300,64,'api-gateway  :8080','Spring Cloud Gateway · JWT · CORS','inf')
b+=box(50,298,300,76,'exam-image-service  :8081','examens, images, masques de référence\nimport BUSI, machine à états','svc')+box(430,298,300,76,'segmentation-service  :8082','jobs, appels IA, Dice et IoU\ncatalogue des modèles','svc')+box(860,298,310,76,'mask-review-service  :8083','file de revue, décision humaine\nhistorique et audit','svc')
b+=box(430,460,300,84,'ai-inference  :8000','FastAPI + PyTorch (TorchScript)\nU-Net et U-Net++, prétraitement figé\nclé d’API interne','ai')
b+=cyl(50,452,130,66,'exam_db','PostgreSQL')+cyl(758,452,130,66,'segmentation_db','PostgreSQL')+cyl(1040,452,130,66,'review_db','PostgreSQL')
b+=cyl(215,452,150,66,'MinIO (S3)','images et masques')
b+=box(50,600,1120,56,'RabbitMQ — exchange topic medvision.events (+ dead-letter exchange medvision.dlx)','','mq')
b+=box(1262,48,211,66,'config-service  :8888','Spring Cloud Config','inf')+box(1262,132,211,66,'discovery-service  :8761','Eureka','inf')
b+=box(1262,450,211,54,'Prometheus  :9090','métriques','obs')+box(1262,520,211,54,'Grafana  :3000','tableaux de bord','obs')+box(1262,590,211,54,'Zipkin  :9411','traces distribuées','obs')
b+=text(1367,262,'Les 4 services Spring\n(gateway + 3 métier)\ns’enregistrent dans Eureka\net lisent leur configuration',12,color='#445A64')
b+=ar([(280,59),(430,59)])+ar([(730,59),(1045,59),(1045,150)],'Authorization Code + PKCE',888,59)+ar([(580,96),(580,150)],'REST + JWT',590,118,anchor='start')+ar([(730,182),(920,182)],'clés publiques (JWKS)',825,182)
b+=ar([(480,214),(480,248),(260,248),(260,298)],'/api/exams, /api/data',360,248)+ar([(580,214),(580,298)],'/api/predictions, /api/models',590,248,anchor='start')+ar([(680,214),(680,232),(1015,232),(1015,298)],'/api/reviews',900,232)
b+=ar([(430,336),(350,336)],'Feign',390,324)+ar([(860,336),(730,336)],'Feign',795,324)
b+=ar([(580,374),(580,460)],'REST /predict\ndisjoncteur, délai 10 s',590,417,anchor='start')
b+=ar([(115,374),(115,452)])+ar([(290,374),(290,452)])+ar([(700,374),(700,402),(823,402),(823,452)])+ar([(1105,374),(1105,452)])
b+=ar([(450,374),(450,400),(340,400),(340,452)])+ar([(900,374),(900,434),(352,434),(352,454)])
b+=ar([(198,374),(198,600)],'exam.imported',198,562,'ev',both=True)+ar([(402,600),(402,424),(490,424),(490,374)],'segmentation.*',402,562,'ev',both=True)+ar([(965,374),(965,600)],'review.completed',965,562,'ev',both=True)
b+=legend(60,690)
arch=svg(1510,712,b)
# ------------------------------------------------ déploiement
b=EXTRA+zone(20,20,1420,150,'PORTS PUBLIÉS SUR LE POSTE')+zone(20,200,1420,400,'RÉSEAU DOCKER INTERNE')
X=[40,275,510,745,980,1215]
for x,(t,s,k) in zip(X,[('medvision-web','nginx\n:5173','ui'),('api-gateway','Java 21\n:8080','inf'),('keycloak','26.0\n:8180','ui'),('grafana','configuré au démarrage\n:3000','obs'),('consoles','Eureka :8761\nRabbitMQ :15672','inf'),('consoles','MinIO :9000, :9001\nPrometheus :9090, Zipkin :9411','obs')]): b+=box(x,56,205,92,t,s,k)
for x,(t,s,k) in zip([40,390,740,1090],[('exam-image-service','420 Mo · :8081','svc'),('segmentation-service','768 Mo · :8082','svc'),('mask-review-service','420 Mo · :8083','svc'),('ai-inference','1,2 Go · :8000\nvolume export_ai_inference (lecture seule)','ai')]): b+=box(x,238,320,72,t,s,k)
b+=cyl(40,392,320,84,'postgres:17','exam_db · segmentation_db · review_db · keycloak_db')+cyl(390,392,320,84,'minio','exam-images · reference-masks · masks · corrected-masks'.replace(' ',' '))+box(740,396,320,76,'rabbitmq:3.13','exchange, files et dead-letter queues','mq')
b+=box(1090,396,320,76,'config-service · discovery-service','configuration :8888 · registre :8761','inf')
b+=box(390,520,320,60,'prometheus','collecte /actuator/prometheus et /metrics','obs')+box(740,520,320,60,'zipkin','réception des traces','obs')
for x in (290,550,900): b+=ar([(377,148),(377,186),(x,186),(x,238)])
b+=ar([(245,102),(275,102)])+ar([(710,286),(725,286),(725,222),(1250,222),(1250,238)])
for i,x in enumerate((150,500,850)):
    b+=f"<path d='M{x} 310V350' stroke='#16374A' stroke-width='1.8'/>"
b+="<path d='M150 350H900' stroke='#16374A' stroke-width='1.8'/>"+ar([(200,350),(200,392)])+ar([(550,350),(550,392)])+ar([(900,350),(900,396)],k='ev')
b+=text(40,618,'Démarrage ordonné par healthchecks : PostgreSQL, RabbitMQ, MinIO → Keycloak, Config, Eureka → services métier et passerelle. Volumes persistants : pgdata, miniodata.',12.5,'start',color='#445A64')
dep=svg(1460,636,b)
# ------------------------------------------------ architecture interne
b=EXTRA; rows=[('web','Contrôleurs REST, erreurs RFC 7807','PredictionController','GlobalExceptionHandler (commun)','inf'),('dto + mapper','Objets échangés, jamais les entités JPA','PredictionRequest, PredictionResponse','PredictionMapper','ui'),('service','Règles métier, transactions','SegmentationService','MaskUtils : Dice, IoU (commun)','svc'),('repository','Spring Data JPA','JobRepository, ResultRepository','FeedbackRepository','db'),('entity','Modèle JPA, transitions d’état','SegmentationJob, SegmentationResult','ModelFeedbackStat','db')]
for i,(n,d,a,c,k) in enumerate(rows):
    y=20+i*100; f,s=C[k]; b+=f"<rect x='300' y='{y}' width='760' height='76' rx='9' fill='{f}' stroke='{s}' stroke-width='1.8'/>"+text(318,y+26,n,15,'start',weight=700)+text(318,y+50,d,12,'start',color='#445A64')+f"<rect x='590' y='{y+9}' width='452' height='58' rx='6' fill='#fff' stroke='{s}'/>"+text(816,y+26,a,12.5,weight=600)+text(816,y+50,c,12.5)
    if i<4: b+=ar([(440,y+76),(440,y+100)])
b+=box(20,20,220,76,'api-gateway','requête REST + JWT','inf')+ar([(240,58),(300,58)])
b+=box(20,220,220,120,'messaging','SegmentationListeners\nOutboxWriter, OutboxRelay\nIdempotency','mq')+ar([(240,258),(300,258)],k='ev',both=True)+box(20,430,220,60,'RabbitMQ','','mq')+ar([(130,340),(130,430)],k='ev',both=True)
b+=box(1120,180,250,156,'client','ExamClient (OpenFeign)\nAiInferenceClient (RestClient\n+ Resilience4j)\nMinioStorage (commun)','ai')+ar([(1060,258),(1120,258)])+box(1120,430,250,60,'exam-image · ai-inference · MinIO','','db')+ar([(1245,336),(1245,430)])
b+=box(1120,20,250,76,'config','SecurityCommon, JpaConfig\nStorageInit','obs')+cyl(590,545,250,60,'segmentation_db','')+ar([(715,496),(715,545)])
inte=svg(1390,616,b)
render.run([('MedVision Smart — Architecture microservices',None,arch,'out/architecture_globale.png'),('MedVision Smart — Déploiement Docker Compose (15 conteneurs)',None,dep,'out/deploiement.png'),('Architecture interne en couches — segmentation-service',None,inte,'out/architecture_interne.png')])
