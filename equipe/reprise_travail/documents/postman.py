import json,pathlib
B='{{gateway}}'
def js(*l): return list(l)
def req(name,method,url,tests,user=None,body=None,form=None,desc=''):
    h=[{'key':'Authorization','value':'Bearer {{token_'+user+'}}'}] if user else []
    r={'method':method,'header':h,'url':url,'description':desc}
    if body: r['header'].append({'key':'Content-Type','value':'application/json'}); r['body']={'mode':'raw','raw':json.dumps(body,indent=2,ensure_ascii=False)}
    if form: r['body']={'mode':'formdata','formdata':form}
    return {'name':name,'event':[{'listen':'test','script':{'type':'text/javascript','exec':tests}}],'request':r}
st=lambda c: f"pm.test('statut {c}', () => pm.response.to.have.status({c}));"
def tok(u):
    return {'name':f'Jeton {u}','event':[{'listen':'test','script':{'type':'text/javascript','exec':js(st(200),f"pm.collectionVariables.set('token_{u}', pm.response.json().access_token);")}}],
      'request':{'method':'POST','header':[],'url':'{{keycloak}}/realms/medvision/protocol/openid-connect/token','body':{'mode':'urlencoded','urlencoded':[{'key':k,'value':v} for k,v in dict(grant_type='password',client_id='medvision-cli',username=u,password='{{password}}').items()]}}}
file=lambda k:{'key':k,'type':'file','src':''}
meta=lambda d:{'key':'metadata','value':json.dumps(d),'type':'text','contentType':'application/json'}
M={'pseudoPatientCode':'P-9101','acquisitionDate':'2026-11-20','referenceCategory':'BENIGN','autoSegment':False}
items=[
 {'name':'0. Authentification (Keycloak)','item':[tok(u) for u in('operateur1','radiologue1','datascientist1','admin1')]},
 {'name':'1. Sécurité','item':[
   req('Sans jeton : 401','GET',B+'/api/exams',js(st(401))),
   req('Rôle insuffisant : 403','GET',B+'/api/reviews',js(st(403)),'operateur1'),
   req('Chemin interne refusé','GET',B+'/internal/exams/x/image-location',js("pm.test('refusé', () => pm.expect(pm.response.code).to.be.oneOf([401,403,404]));"),'admin1')]},
 {'name':'2. exam-image-service','item':[
   req('Importer un examen : 201','POST',B+'/api/exams',js(st(201),"pm.test('statut IMPORTED', () => pm.expect(pm.response.json().status).to.eql('IMPORTED'));","pm.collectionVariables.set('examId', pm.response.json().id);"),'operateur1',form=[file('file'),meta(M)],desc='Choisir une image PNG ou JPEG dans le champ file.'),
   req('Champ identifiant refusé : 400','POST',B+'/api/exams',js(st(400)),'operateur1',form=[file('file'),meta({**M,'patientName':'X'})],desc='Même image ; le champ patientName est inconnu du contrat.'),
   req('Importer un lot BUSI : 202','POST',B+'/api/data/import',js(st(202),"pm.test('rapport', () => pm.expect(pm.response.json()).to.have.property('imported'));"),'datascientist1',form=[file('archive')],desc='Archive ZIP au format BUSI (benign/, malignant/, normal/).'),
   req('Lister les examens : 200','GET',B+'/api/exams?page=0&size=20',js(st(200),"pm.test('page', () => pm.expect(pm.response.json().content).to.be.an('array'));"),'operateur1'),
   req('Lire un examen : 200','GET',B+'/api/exams/{{examId}}',js(st(200)),'operateur1'),
   req('Contrat commun /api/observations/{id} : 200','GET',B+'/api/observations/{{examId}}',js(st(200),"pm.test('même examen', () => pm.expect(pm.response.json().id).to.eql(pm.collectionVariables.get('examId')));"),'operateur1'),
   req('Historique de l’examen : 200','GET',B+'/api/exams/{{examId}}/history',js(st(200)),'operateur1')]},
 {'name':'3. segmentation-service','item':[
   req('Segmenter avec U-Net et U-Net++ : 201','POST',B+'/api/predictions',js(st(201),"const j = pm.response.json();","pm.test('deux résultats', () => pm.expect(j.results.length).to.eql(2));","pm.test('Dice inter-modèles', () => pm.expect(j.interModelDice).to.be.within(0, 1));","pm.collectionVariables.set('predictionId', j.id);"),'operateur1',{'examId':'{{examId}}','models':['UNET','UNETPP']}),
   req('Lire une prédiction : 200','GET',B+'/api/predictions/{{predictionId}}',js(st(200)),'operateur1'),
   req('URL du masque U-Net++ : 200','GET',B+'/api/predictions/{{predictionId}}/masks/UNETPP/url',js(st(200),"pm.test('url', () => pm.expect(pm.response.json().url).to.include('http'));"),'operateur1'),
   req('Examen inconnu : 404','POST',B+'/api/predictions',js(st(404)),'operateur1',{'examId':'00000000-0000-0000-0000-000000000000','models':['UNET']}),
   req('Catalogue des modèles : 200','GET',B+'/api/models',js(st(200)),'operateur1')]},
 {'name':'4. mask-review-service','item':[
   req('File de revue : 200','GET',B+'/api/reviews?examId={{examId}}',js(st(200),"const t = pm.response.json().content[0];","pm.test('tâche créée par événement', () => pm.expect(t).to.be.an('object'));","if (t) pm.collectionVariables.set('reviewId', t.id);"),'radiologue1'),
   req('Prendre en charge : 200','POST',B+'/api/reviews/{{reviewId}}/claim',js(st(200),"pm.collectionVariables.set('reviewVersion', pm.response.json().task.version);"),'radiologue1'),
   req('Valider le masque U-Net++ : 200','POST',B+'/api/reviews/{{reviewId}}/decision',js(st(200)),'radiologue1',form=[{'key':'decision','type':'text','contentType':'application/json','value':'{"decision":"VALIDATED","chosenModel":"UNETPP","comment":"contour correct","version":{{reviewVersion}}}'}]),
   req('Journal d’audit : 200','GET',B+'/api/reviews/{{reviewId}}/history',js(st(200),"pm.test('CREATED, CLAIMED, DECIDED', () => pm.expect(pm.response.json().map(x => x.action)).to.eql(['CREATED','CLAIMED','DECIDED']));"),'radiologue1'),
   req('Examen VALIDATED','GET',B+'/api/exams/{{examId}}',js(st(200),"pm.test('VALIDATED', () => pm.expect(pm.response.json().status).to.eql('VALIDATED'));"),'operateur1'),
   req('Statistiques de revue : 200','GET',B+'/api/reviews/stats',js(st(200)),'admin1')]}]
col={'info':{'name':'MedVision Smart — tests REST','description':'Exécuter les dossiers dans l’ordre. Plateforme démarrée avec docker compose up. Les comptes sont ceux du realm de démonstration.','schema':'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'},'item':items,
 'variable':[{'key':k,'value':v} for k,v in {'gateway':'http://localhost:8080','keycloak':'http://localhost:8180','password':'Demo!2026','examId':'','predictionId':'','reviewId':'','reviewVersion':'0',**{f'token_{u}':'' for u in('operateur1','radiologue1','datascientist1','admin1')}}.items()]}
pathlib.Path('tests-rest/MedVision.postman_collection.json').write_text(json.dumps(col,indent=2,ensure_ascii=False),encoding='utf8')
print(sum(len(f['item']) for f in items),'requêtes')
