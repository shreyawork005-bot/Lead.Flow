
import os,tempfile,unittest
import app as lf
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); lf.DB_PATH=os.path.join(self.tmp.name,"test.db"); lf.init_db()
  lf.app.config.update(TESTING=True,SECRET_KEY="test"); self.c=lf.app.test_client()
 def tearDown(self): self.tmp.cleanup()
 def token(self):
  self.c.get("/register")
  with self.c.session_transaction() as s: return s["_csrf"]
 def register(self):
  return self.c.post("/register",data={"_csrf":self.token(),"name":"Test Realty","email":"test@example.com","password":"password123"},follow_redirects=True)
 def test_register_dashboard(self):
  r=self.register(); self.assertEqual(r.status_code,200); self.assertIn(b"Total enquiries",r.data)
 def test_lead_create_edit_delete(self):
  self.register(); self.c.post("/leads/new",data={"_csrf":self.token(),"name":"Asha"},follow_redirects=True)
  with lf.db() as d: lid=d.execute("SELECT id FROM leads").fetchone()["id"]
  self.c.post(f"/leads/{lid}/edit",data={"_csrf":self.token(),"name":"Asha Updated","status":"Contacted"},follow_redirects=True)
  self.assertIn(b"Asha Updated",self.c.get("/leads").data)
  self.c.post(f"/leads/{lid}/delete",data={"_csrf":self.token()},follow_redirects=True)
  self.assertIn(b"No leads found",self.c.get("/leads").data)
 def test_public_form(self):
  self.register()
  with lf.db() as d: slug=d.execute("SELECT slug FROM businesses").fetchone()["slug"]
  p=lf.app.test_client(); p.get(f"/business/{slug}/enquiry")
  with p.session_transaction() as s: t=s["_csrf"]
  self.assertIn(b"Thanks",p.post(f"/business/{slug}/enquiry",data={"_csrf":t,"name":"Visitor"}).data)
 def test_other_pages(self):
  self.register()
  for path in ["/analytics","/followups","/settings","/export.csv","/health"]: self.assertEqual(self.c.get(path).status_code,200,path)
 def test_csrf(self):
  self.c.get("/register"); self.assertEqual(self.c.post("/register",data={"name":"x"}).status_code,400)
if __name__=="__main__": unittest.main()
