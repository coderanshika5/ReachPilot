import http.cookiejar, json, tempfile, threading, unittest, urllib.error, urllib.request
from pathlib import Path
from email import message_from_bytes, policy
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import server
class HTTPTests(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server,"DB",Path(tmp)/"test.sqlite3"):
            server.init()
            httpd=ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
            thread=threading.Thread(target=httpd.serve_forever,daemon=True);thread.start()
            try:
                base=f"http://127.0.0.1:{httpd.server_port}/api/"
                c=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
                def api(path,data=None):
                    with c.open(urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={"Content-Type":"application/json"})) as r:
                        return json.load(r)
                self.assertEqual(len(api("state")["people"]),41)
                p=api("extract",{"text":"Demo Student\nB.Tech Example University\nSkills: Python, Node.js, AI, SQL\nProject: Built a REST API"})["profile"]
                p["city"]="Bengaluru"; x=api("profile",p)
                person=x["people"][0]["id"]; d=api("draft",{"person":person})
                with self.assertRaises(urllib.error.HTTPError):api("test",{"person":person,**d,"approved":False})
                o=api("test",{"person":person,**d,"approved":True,"smtp":False})["outreach"][0]
                self.assertEqual(o["status"],"Test captured")
                with c.open(base+"eml/"+str(o["id"])) as r: eml=r.read()
                self.assertEqual(str(message_from_bytes(eml,policy=policy.default)["To"]),"self@reachpilot.test")
                self.assertEqual(api("status",{"id":o["id"],"status":"Replied"})["outreach"][0]["status"],"Replied")
                self.assertEqual(api("state")["outreach"][0]["status"],"Replied")
                with urllib.request.urlopen(base+"state") as r: self.assertEqual(json.load(r)["outreach"],[])
                api("reset",{});self.assertFalse(api("state")["outreach"])
            finally:
                httpd.shutdown();httpd.server_close();thread.join()
if __name__=="__main__": unittest.main()
