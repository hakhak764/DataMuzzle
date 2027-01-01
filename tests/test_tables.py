"""Values under the title of a column, in a pasted table or in what a command prints: hidden by the gateway and by the coding plugins.
Every value here is invented."""
import json
import random
import subprocess
import sys
import time
from pathlib import Path

import pytest

from gateway.pii import detect, redact
from integrations import agent_core as core

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("DATAMUZZLE_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.delenv("DATAMUZZLE_PROFILE", raising=False)


def plugin(text: str, profile: str) -> str:
    """As the Claude Code hooks and the OpenCode plugin hide it (both call Vault.mask)."""
    vault = core.Vault("t")
    masked, _ = vault.mask(text, profile)
    assert vault.restore(masked)[0] == text
    return masked


LAYERS = {"gateway": lambda text: redact(text)[0], "plugin, dev": lambda text: plugin(text, "dev"), "plugin, full": lambda text: plugin(text, "full")}
every_layer = pytest.mark.parametrize("hide", LAYERS.values(), ids=LAYERS)

PASTED = {   # name: (text, values that must be hidden, what must stay)
    "csv": ("user,password,plan\nmehdi77,tournesol,pro\nsalma,abc def,free\n", ["tournesol", "abc def"], ["user,password,plan", "pro", "free"]),
    "from Excel": ("Site\tLogin\tMot de passe\nGmail\tnadia\ttournesol\nFacebook\tnadia\tSoleil2024\n", ["tournesol", "Soleil2024"], ["Gmail\t", "Facebook\t"]),
    "semicolons": ("Nom;Passeport;Ville\r\nZdravko Ilic;X1234567;Tunis\r\nAda Obi;N/A;Lagos\r\n", ["Zdravko Ilic", "X1234567", "Ada Obi"], ["N/A", "\r\n"]),
    "arabic": ("الموقع\tالمستخدم\tكلمة السر\nفيسبوك\tسالم\tقمر2024\n", ["قمر2024"], ["فيسبوك"]),
    "arabic ids": ("المدينة;رقم الجواز;الرقم الوطني\nصفاقس;Z123456;08452196\n", ["Z123456", "08452196"], ["رقم الجواز;الرقم الوطني"]),
    "markdown": ("| Full name | CIN | Total |\n|---|---|---|\n| Ada Obi | 08452196 | 12 |\n", ["Ada Obi", "08452196"], ["|---|---|---|", "| 12 |"]),
    "psql": (" id | email       | password_hash\n----+-------------+---------------\n  1 | ada@mail.tn | tournesol77\n(1 row)\n", ["ada@mail.tn", "tournesol77"], ["  1 |", "(1 row)"]),
    "mysql": ("+----+-----------+\n| id | passwd    |\n+----+-----------+\n|  1 | tournesol |\n+----+-----------+\n", ["tournesol"], ["|  1 |"]),
    "chrome export": ("name,url,username,password,note\nfacebook.com,https://www.facebook.com/login,ntrabelsi,Soleil2024!,\n", ["Soleil2024!"], ["facebook.com"]),
    "a space after each comma": ("Site, Password\nGmail, Soleil2024!\nFB, chocolat\n", ["Soleil2024", "chocolat"], ["Gmail", "FB"]),
    "columns of spaces": ("Site      Login     Password\nGmail     nadia     tournesol\nFB        karim     chocolat\n", ["tournesol", "chocolat"], ["Gmail     "]),
    "pandas": ("    user   password\n0    ada  tournesol\n1    bob   chocolat\n", ["tournesol", "chocolat"], ["user   password"]),
    "sqlite": ("id  login  password\n--  -----  ---------\n1   ada    tournesol\n2   bob    chocolat\n", ["tournesol", "chocolat"], ["id  login"]),
    "html": ("<table>\n<tr><th>Site</th><th>Mot de passe</th></tr>\n<tr><td>Gmail</td><td>tournesol</td></tr>\n<tr>\n  <td>FB</td>\n  <td>chocolat</td>\n</tr>\n</table>",
             ["tournesol", "chocolat"], ["Gmail", "<th>Mot de passe</th>", "</table>"]),
    "html with an empty cell": ("<tr><th>Site</th><th>Note</th><th>Password</th></tr><tr><td>Gmail</td><td></td><td>tournesol</td></tr>", ["tournesol"], ["Gmail"]),
    "inside JSON": ('{"csv":"user;password\\nada;tournesol\\nbob;soleil"}', ["tournesol", "soleil"], ['{"csv":"user;password\\n']),
    "JSON inside JSON": (json.dumps({"body": json.dumps({"csv": "user\tpassword\nada\ttournesol\nbob\tsoleil"})}), ["tournesol", "soleil"], ["password"]),
    "numbered lines": ("     1\tuser,password\n     2\tada,tournesol\n     3\tbob,soleil\n", ["tournesol", "soleil"], ["     2\t"]),
    "numbered lines, tabs": ("     1\tuser\tpassword\n     2\tada\ttournesol\n     3\tbob\tsoleil\n", ["tournesol", "soleil"], ["     3\t"]),
    "below a message": ("Hi,\nHope\nyou\nare\nfine.\nHere\nare them:\nSite, Password\nGmail, tournesol\nFB, chocolat\n", ["tournesol", "chocolat"], ["Gmail"]),
    "below a question": ("Pourquoi cette requête est lente ?\n\n\n\n\n\nMerci\n\nville;cin;mot de passe\nSfax;08452196;tournesol\nGabes;08452197;soleil\n",
                         ["08452196", "08452197", "tournesol", "soleil"], ["Pourquoi cette requête est lente ?", "ville;cin;mot de passe"]),
    "titles that are also words of a program": ("type;login;password\nmail;ada;tournesol\nftp;bob;soleil\n", ["tournesol", "soleil"], ["mail;", "ftp;"]),
    "titles that begin like a program": ("case id;password\n12;tournesol\n13;soleil\n", ["tournesol", "soleil"], ["case id;password"]),
    "class": ("class\tstudent\tpassword\n3B\tada\ttournesol\n3B\tbob\tsoleil\n", ["tournesol", "soleil"], ["3B\t"]),
    "a cell too many": ("email;password;note\na@b.tn;tournesol;x\nb@b.tn;x;soleil;y\n", ["tournesol", "soleil"], []),
    "a form": ("Login;adm;Mot de passe;tournesol\n", ["tournesol"], ["Login;"]),
    "label and value": ("| Champ | Valeur |\n|---|---|\n| WiFi password | tournesol |\n", ["tournesol"], ["WiFi password"]),
    "payroll": ("Matricule\tNom\tN° CNSS\tNet\n4512\tHamdi\t1234567890\t980,500\n4517\tZoghlami\t2234567890\t1 020,100\n", ["4512", "1234567890", "4517", "2234567890"], ["980,500", "1 020,100"]),
    "a diff": ("diff --git a/users.csv b/users.csv\n--- a/users.csv\n+++ b/users.csv\n@@ -1,3 +1,3 @@\n user,password\n ada,tournesol\n-bob,soleil\n+bob,mimosa\n",
               ["tournesol", "soleil", "mimosa"], ["\n-bob,", "\n+bob,", "@@ -1,3 +1,3 @@"]),
    "a diff with its title in the mark": ("@@ -12,3 +12,4 @@ user,password\n ada,tournesol\n+bob,mimosa\n", ["tournesol", "mimosa"], ["\n+bob,"]),
    "rows of JSON": ('{"values":[["user","password"],["ada","tournesol"],["bob","soleil"]]}', ["tournesol", "soleil"], ['{"values":[["user","password"],["ada","', '"]]}']),
    "rows of JSON, one cell a line": (json.dumps({"values": [["user", "password"], ["ada", "tournesol"], ["bob", "soleil"]]}, indent=2), ["tournesol", "soleil"], ['"ada",\n      "']),
    "records of JSON": ('[{"user":"ada","password":"tournesol"},{"user":"bob","password":"soleil"}]', ["tournesol", "soleil"], ['{"user":"ada","password":"']),
    "SQL": ("INSERT INTO `users` (`id`, `login`, `password`) VALUES (1,'ada','tournesol'),(2,'bob','so,leil');\nSELECT 1;\n", ["tournesol", "so,leil"], ["(1,'ada','", "SELECT 1;"]),
    "a dump of MySQL": ("CREATE TABLE `users` (\n  `id` int(11) NOT NULL,\n  `login` varchar(80),\n  `password` varchar(255) NOT NULL,\n  PRIMARY KEY (`id`)\n) ENGINE=InnoDB;\n\n"
                        "INSERT INTO `users` VALUES (1,'ada','tournesol'),(2,'bob',NULL),(3,'eve','soleil');\n", ["tournesol", "soleil"], ["(2,'bob',NULL)", "varchar(255)"]),
    "a dump of PostgreSQL": ("COPY public.users (id, login, password) FROM stdin;\n1\tada\ttournesol\n2\tbob\tsoleil\n\\.\n", ["tournesol", "soleil"], ["1\tada\t"]),
    "a function in SQL": ("INSERT INTO users (login, password) VALUES ('ada', crypt('tournesol', gen_salt('bf')));", ["tournesol"], ["crypt(", "('ada', "]),
    "SQL, one statement a row": ("INSERT INTO users (login, password) VALUES ('ada','tournesol');\nINSERT INTO users (login, password) VALUES ('bob','chocolat');\n", ["tournesol", "chocolat"],
                                 ["\nINSERT INTO users (login, password) VALUES ('bob','"]),
    "SQL in double quotes": ('REPLACE INTO users (login, password) VALUES ("ada", "tournesol"), ("bob", "so""leil");\n', ["tournesol", "leil"], ['("ada", "']),
    "SQL in a program": ("cur.execute(\"INSERT INTO users (login, password) VALUES ('ada', 'tournesol')\")\nprint(\"done\", 12)\n", ["tournesol"], ['print("done", 12)']),
    "columns and rows of JSON": ('{"columns":["login","password"],"rows":[["ada","tournesol"],["bob","chocolat"]]}', ["tournesol", "chocolat"], ['"rows":[["ada","']),
    "JSON of pandas": ('{"columns":["id","password"],"index":[0,1],"data":[[1,"tournesol"],[2,"chocolat"]]}', ["tournesol", "chocolat"], ['"index":[0,1],"data":[[1,"']),
    "records of JSON with odd ones": ('[{"user":"ada","password":"tournesol"},{"user":"bob","password":"mon chien"},{"user":"eve","password":"abc(1"},{"user":"zed","password":"tournesol"}]',
                                      ["tournesol", "mon chien", "abc(1"], ['"user":"bob"']),
    "numbers with points": ("Nombre;DNI\nAda Lopez;12.345.678\nBob Ruiz;23.456.789\n", ["12.345.678", "23.456.789"], ["Nombre;DNI"]),
    "a number and a remark": ("Nom;CIN\nAda;08452196 (Tunis)\nBob;08452197 expirée\n", ["08452196", "08452197"], ["Nom;CIN"]),
    "passwords that look like names of variables": ("user;password\nada;SOLEIL_2024\nbob;TUNIS_2025\n", ["SOLEIL", "TUNIS"], ["ada;"]),
    "passwords that are plain words": ("user;password\nada;Strong\nbob;Best\n", ["Strong", "Best"], ["ada;"]),
    "slashes": ("Voici les accès :\n\nPoste / Session / Nouveau mot de passe\nAccueil / accueil / tournesol\nCaisse 1 / caisse1 / Soleil1-tmp\n", ["tournesol", "Soleil1-tmp"], ["Accueil / accueil / "]),
    "dashes": ("login - password\nada - tournesol\nbob - soleil\n", ["tournesol", "soleil"], ["ada - "]),
    "cells that end in a sign of a frame": ("user      password    role\nada       tourne+     admin\nbob       soleil|     user\n", ["tourne", "soleil"], ["ada       "]),
    "bold titles in HTML": ("<table><tr><td><b>User</b></td><td><b>Password</b></td></tr><tr><td>ada</td><td><code>tournesol</code></td></tr></table>", ["tournesol"], ["ada", "<b>Password</b>"]),
    "a form, one line a field": ("Nom\tHaddad\nPortable\t0655 31 92 47\nCourriel\ta.haddad@mail.tn\nNé(e) le\t18/05/1996\n", ["Haddad", "0655 31 92 47", "haddad@mail.tn", "18/05/1996"], ["Nom\t", "Né(e) le\t"]),
    "passwords with strange signs": ("login,password\nada,$oleil\nbob,<soleil>\neve,{abc}\nzed,***a\n", ["$oleil", "soleil", "{abc}", "***a"], ["ada,"]),
    "other words for a password": ("Site;Code de déverrouillage\nDépôt;4821\n\nالموقع;رمز القفل\nالمخزن;5-5-1-7\n\nsite;safe combination\nshop;31-07-55\n", ["4821", "5-5-1-7", "31-07-55"], ["Dépôt;"]),
    "names under a role": ("Volunteer;Phone\nAda Obi;0113 278 4406\nZdravko Ilic;07700 184 552\n", ["Ada Obi", "Zdravko Ilic", "0113 278 4406"], ["Volunteer;Phone"]),
    "last names": ("First name,Last name,Phone\nZdravko,Ilicov,0113 278 4406\nPrudenza,Okonkwo,07700 184 552\n", ["Ilicov", "Okonkwo", "Zdravko"], ["Last name"]),
    "a contact": ("Module;Responsable;Contact\nweb;Karim Haddad;k.haddad@mail.tn\napp;Salma Trabelsi;s.t@mail.tn\n", ["k.haddad@mail.tn", "s.t@mail.tn"], ["web;"]),
    "days as titles": ("Matricule;01;02;03\n4512;8;8;0\n4517;8;4;8\n", ["4512", "4517"], ["Matricule;01;02;03", ";8;4;8"]),
    "titles with points": ("Mat.sal     N.CNSS        S.Brut\n4512        1234567890    1 980,500\n4517        2234567890    2 020,100\n", ["1234567890", "2234567890"], ["S.Brut", "1 980,500"]),
    "quoted in a mail": ("> | login | password |\n> |---|---|\n> | ada | tournesol |\n", ["tournesol"], ["> |---|---|"]),
}


T, S = "tournesol", "soleil"
FOUND_BY_A_REVIEWER = {   # name: (text, values that must be hidden)
    "1 psql+code":(" login | password\n-------+----------\n ada   | tournesol\n(1 row)\n\nshop=# select 1;\n",[T]),
    "1 psql ;":(" login | password\n-------+----------\n ada   | tournesol\n bob   | mimosa;\n eve   | *abc\n zed   | soleil\n",[T,S,"mimosa","*abc"]),
    "1 psql json":('{"out": " login | password\\n-------+---\\n ada   | tournesol\\n(1 row)\\n"}',[T]),
    "2 rec in json":(json.dumps({"o": json.dumps([{"login":"ada","password":"Kx9!vb2Q"},{"login":"bob","password":"Pain2024!"}])}),["Kx9!","Pain2024"]),
    "2 \\u keys":(json.dumps([{"المستخدم":"ada","كلمة السر":"tournesol"},{"المستخدم":"bob","كلمة السر":"soleil"}]),[T,S]),
    "3 comma code":("login, password\nada, tournesol\n\nprint(f(x))\n",[T]),
    "3 symbols":("login, password\nada, x}9&q(b)\nbob, {a=b;\neve, tournesol\n",[T,"x}9","{a=b"]),
    "4 powershell":("UserName Password\n-------- --------\nada      tournesol\nbob      soleil\n",[T,S]),
    "4 sqlcmd3":("login password  city\n----- --------- -----\nada   tournesol Sfax\nbob   soleil    Tunis\n",[T,S]),
    "5 pandas":("   login   password  city\n0    ada  tournesol  Sfax\n1    bob  chaton12,  Tunis\n",[T,"chaton12"]),
    "5 colon":("User:     Password:     City:\nada       tournesol     Sfax\n",[T]),
    "6 psql1":(" password\n-----------\n tournesol\n soleil\n(2 rows)\n",[T,S]),
    "6 df1":("    password\n0  tournesol\n1     soleil\n",[T,S]),
    "6 col":("password\nKx9!vb2Q\nPain2024!\n",["Kx9","Pain2024"]),
    "6 pass col":("Passport\nX1234567\nZ7654321\n",["X1234567","Z7654321"]),
    "6 yaml late":("a: 1\nb: 2\nc: 3\nd: 4\ne: 5\nf: 6\npasswords:\n  - tournesol\n  - soleil\n",[T,S]),
    "7 mail ;":("> Password;Login\n> tournesol;ada\n",[T]),
    "7 mail tab":("> Passport\tName\n> X1234567\tada\n",["X1234567"]),
    "7 mail pair":("> Password\ttournesol\n",[T]),
    "8 gw rec":('[{"login":"ada","password":"Y],_mfsB4Hb{"},{"login":"bob","password":"tournesol"}]',["mfsB4",T]),
    "9 mssql":("INSERT [dbo].[Users] ([Login], [Password]) VALUES (N'ada', N'tournesol')\n",[T]),
    "9 comment":("INSERT INTO users (login, password) VALUES\n-- admin\n('ada', 'tournesol'), -- bob\n('bob', 'soleil');\n",[T,S]),
    "9 create":("CREATE TABLE users (\n id uuid DEFAULT (uuid()),\n login varchar(20) COMMENT 'plain; x',\n password text -- secret; yes\n);\nINSERT INTO users VALUES (1,'ada','tournesol');\n",[T]),
    "9 overriding":("INSERT INTO users (id, login, password) OVERRIDING SYSTEM VALUE VALUES (1, 'ada', 'tournesol');\n",[T]),
    "9 cast":("INSERT INTO users (login, born, password) VALUES ('ada', CAST('1990-01-01' AS DATE), 'tournesol'), ('bob', NULL, 'soleil');\n",[T,S]),
    "9 copy csv":("COPY users (id, login, password) FROM stdin WITH (FORMAT csv);\n1,ada,tournesol\n\\.\n",[T]),
    "10 log":("2026-12-01 10:00:01 login;password\n2026-12-01 10:00:01 ada;tournesol\n",[T]),
    "10 gha":("2026-12-01T10:00:01.1Z login\tpassword\n2026-12-01T10:00:01.2Z ada\ttournesol\n",[T]),
    "10 #":("# login,password\nada,tournesol\n",[T]),
    "10 #tab":("# login\tpassword\nada\ttournesol\n",[T]),
    "11 py":("[['login', 'password'], ['ada', 'tournesol']]\n",[T]),
    "11 tuples":("[('login', 'password'), ('ada', 'tournesol'), ('bob', 'soleil')]\n",[T,S]),
    "11 columnar":('{"login":["ada","bob"],"password":["tournesol","soleil"]}',[T,S]),
    "11 pins":('[{"pin":4821},{"pin":9034}]',["4821","9034"]),
    "11 pydict":("{'login': 'ada', 'password': 'tournesol'}\n{'login': 'bob', 'password': 'soleil'}\n",[T,S]),
    "11 mongosh":("[\n  { login: 'ada', password: 'tournesol' },\n  { login: 'bob', password: 'soleil' }\n]\n",[T,S]),
    "12 people":("1\n2\n3\n4\n5\nnom,tel,ddn\nHaddad,98452117,12/05/1990\nKhan,22145789,01/02/1985\n",["98452117","12/05/1990","22145789"]),
    "13 div":("<table><tr><td><div>Login</div></td><td><div>password</div></td></tr><tr><td><div>ada</div></td><td><div>tournesol</div></td></tr></table>",[T]),
    "13 nbsp":("<table><tr><td>Login</td><td>Mot&nbsp;de&nbsp;passe</td></tr><tr><td>ada</td><td>tournesol</td></tr></table>",[T]),
    "13 à changer":("Login;Mot de passe à changer à la première connexion\nada;tournesol\nbob;soleil\n",[T,S]),
    "13 ssh":("host;SSH key\nweb;tournesol\n",[T]), "13 rep":("site;Réponse à la question secrète\nweb;tournesol\n",[T]), "13 pass wifi":("lieu;Pass WiFi\nsalon;tournesol\n",[T]),
    "emspace":("Login\u2003\u2003Password\nada\u2003\u2003tournesol\n",[T]),
    "many pw first":("password,user\ntournesol,ada\nsoleil,bob\n",[T,S]),
    # and in the third round: what programs write
    "3 sql subselect":("INSERT INTO users (login, password, role_id) VALUES ('ada','tournesol',(SELECT id FROM roles WHERE name='admin')), ('bob','chocolat',2);",[T,"chocolat"]),
    "3 sql func":("INSERT INTO users (id, login, password) VALUES (public.uuid_generate_v4(),'ada','tournesol'), (public.uuid_generate_v4(),'bob','chocolat');",[T,"chocolat"]),
    "3 sql date":("INSERT INTO users (d, login, password) VALUES (DATE '2024-01-01','ada','tournesol'), (NOW() - INTERVAL '3 days','bob','chocolat');",[T,"chocolat"]),
    "3 sql ops":("INSERT INTO users (a, login, password) VALUES (60*60,'ada','tournesol'), (@@identity,'bob','chocolat'), ('x' || 'y','eve','mimosa');",["tournesol","chocolat","mimosa"]),
    "3 sql comment":("INSERT INTO users (login, password) VALUES ('ada','tournesol') -- first\n, ('bob','chocolat');",[T,"chocolat"]),
    "3 sql diff":("@@ -1,1 +1,3 @@\n+INSERT INTO users (login, password) VALUES\n+('ada','tournesol'),\n+('bob','chocolat');",[T,"chocolat"]),
    "3 sql mail":("> INSERT INTO users (login, password) VALUES\n> ('ada','tournesol'),\n> ('bob','chocolat');",[T,"chocolat"]),
    "3 json diff":("@@ -1,1 +1,3 @@\n+[[\"login\",\"password\"],\n+[\"ada\",\"tournesol\"],\n+[\"bob\",\"chocolat\"]]",[T,"chocolat"]),
    "3 dot csv":("users.login,users.password\nada,tournesol\nbob,chocolat",[T,"chocolat"]),
    "3 dot drawn":("+-------------+----------------+\n| users.login | users.password |\n+-------------+----------------+\n| ada         | tournesol      |\n| bob         | chocolat       |\n+-------------+----------------+",[T,"chocolat"]),
    "3 dot spaces":("users.login   users.password\nada           tournesol\nbob           chocolat",[T,"chocolat"]),
    "3 dot json":('[["users.login","users.password"],["ada","tournesol"],["bob","chocolat"]]',[T,"chocolat"]),
    "3 remark note":("login;password;note\nada;tournesol;//perso\nbob;chocolat;x",[T,"chocolat"]),
    "3 remark pass":("login,password\nada,//tournesol\nbob,chocolat",["//tournesol","chocolat"]),
    "3 remark pass2":("login;password\nada;/*nRCWoZ!3\nbob;chocolat",["/*nRCWoZ!3","chocolat"]),
    "3 col json":('{"login":["ada","bob"],"password":["Password123!","tournesol"]}',["Password123!","tournesol"]),
    "3 list":("password\n--------\nZebre77x\nPassword123!\ntournesol",["Zebre77x","Password123!","tournesol"]),
    "3 records":('[{"login":"ada","password":"Password1"},{"login":"bob","password":"tournesol"}]',["Password1","tournesol"]),
    "3 py lines":("['login', 'password']\n['ada', 'tournesol']\n['bob', 'chocolat']",[T,"chocolat"]),
    "3 json lines":('["login","password"]\n["ada","tournesol"]\n["bob","chocolat"]',[T,"chocolat"]),
    "3 tuple lines":("('login', 'password')\n('ada', 'tournesol')\n('bob', 'chocolat')",[T,"chocolat"]),
    "3 brace":('[["login","password"],["ada","}tournesol"],["bob","chocolat"]]',["}tournesol","chocolat"]),
    "3 brace mid":('[["login","password","city"],["ada","]tournesol","Tunis"],["bob","chocolat","Sfax"]]',["]tournesol","chocolat"]),
    "3 col bracket":('{"login":["ada","bob"],"password":["tournesol","mimosa[1"]}',["tournesol","mimosa[1"]),
    "3 sql names":("INSERT INTO [dbo].[User Accounts] ([Login], [Password]) VALUES (N'ada', N'tournesol')",[T]),
    "3 sql temp":("CREATE TEMP TABLE u (id int, password text); INSERT INTO u VALUES (1,'tournesol');",[T]),
    "3 sql case":("CREATE TABLE Users (id int, password text);\nINSERT INTO users VALUES (1,'tournesol');",[T]),
    "3 sql alias":("INSERT INTO users AS u (login, password) VALUES ('ada','tournesol');",[T]),
    "3 sql value":("INSERT INTO `my-users` (login, password) VALUE ('ada','tournesol');",[T]),
    "3 sql output":("INSERT INTO users (login, password) OUTPUT inserted.id VALUES ('ada','tournesol');",[T]),
    "3 split":('{"columns":["login","password"],"index":["2024-01-01","2024-01-02"],"data":[["ada","tournesol"],["bob","chocolat"]]}',[T,"chocolat"]),
    "3 split key":('{"columns":["login","password"],"count":2,"rows":[["ada","tournesol"],["bob","chocolat"]]}',[T,"chocolat"]),
    "3 pass":("id;nickname;pass\n1;ada;tournesol\n2;bob;chocolat",[T,"chocolat"]),
    "3 pass2":("phone;pass\n+21698123456;tournesol\n+21698123457;chocolat",[T,"chocolat"]),
    "3 py rows":("rows = [('login', 'password'), ('ada', 'tournesol'), ('bob', 'it\\'s me')]",[T]),
    "3 py dict":("[{'login': 'ada', 'password': 'tournesol'}, {'login': 'bob', 'password': 'chocolat'}]",[T,"chocolat"]),
    "3 nested":('{"output":"[[\\"login\\",\\"password\\"],[\\"ada\\",\\"tournesol\\"]]"}',[T]),
    # and in the fourth
    "4 cast":("INSERT INTO users (login, pin) VALUES ('ada',482193::int), ('bob',771204 /* x */), ('eve',662310 -- x\n), ('zed', 4821 + 1);",["482193","771204","662310","4821"]),
    "4 row":("INSERT INTO users (login, password) VALUES ROW('ada','tournesol'), ROW('bob','chocolat');",[T,"chocolat"]),
    "4 pin.code":("login;pin.code\nada;4821\nbob;7712",["4821","7712"]),
    "4 passport.no":("nom,passport.no\nada,XK448213\nbob,ZT991177",["XK448213","ZT991177"]),
    "4 api.key":("service;api.key\nweb;tournesol\ndb;chocolat",[T,"chocolat"]),
    "4 no":("Newsletter;N\nCode PIN;4821\n",["4821"]),
    "4 no md":("Champ | Valeur\nNewsletter | N\nCode PIN | 4821",["4821"]),
    "4 no fr":("Nom;Karim\nActif;N\nMot de passe;48213344",["48213344"]),
    "4 next title":("Mots de passe :\ntournesol\nchocolat\nCode PIN 2 :\n4821\n",[T,"chocolat"]),
    "4 next title en":("Passwords:\nKx9!vb2Q\ntournesol\nAPI key 2:\nfoo",["Kx9!vb2Q",T]),
    "4 dict in row":("[[1, {'login': 'ada', 'password': 'tournesol'}], [2, {'login': 'bob', 'password': 'chocolat'}]]",[T,"chocolat"]),
    "4 quote":("{'login': ['ada', 'bob'], 'password': ['tour\"nesol', 'chocolat']}",['tour"nesol',"chocolat"]),
    "4 true":('[["login","password"], true, ["ada","tournesol"],["bob","chocolat"]]',[T,"chocolat"]),
}


@every_layer
@pytest.mark.parametrize("text, hidden", FOUND_BY_A_REVIEWER.values(), ids=FOUND_BY_A_REVIEWER)
def test_tables_found_by_a_reviewer(hide, text, hidden):
    masked = hide(text)
    assert not [x for x in hidden if x in masked], masked


@every_layer
@pytest.mark.parametrize("text, hidden, stays", PASTED.values(), ids=PASTED)
def test_what_stands_under_a_title_is_hidden(hide, text, hidden, stays):
    masked = hide(text)
    assert not [x for x in hidden if x in masked], masked
    assert not [x for x in stays if x not in masked], masked


@pytest.mark.parametrize("text", [
    # programs, and what they print
    "type User struct {\n\tID       int    // key\n\tPassword string // hashed\n\tToken    string `json:\"token\"`\n\tEmail    string\n}\n",
    "static struct {\n  char *password;   /* the password */\n  char *token;      /* the token */\n  int   count;      /* how many */\n} x;\n",
    "def login(\n    self,\n    password,\n    remember=False,\n):\n    pass\n", "const {\n  host,\n  password,\n  port = 3306,\n} = options;\n",
    "for index, token, value in tokens:\n    yield match.start(1), token, match.group(1)\n    yield match.start(2), Punctuation, match.group(2)\n",
    "secretType: none|ssh|cookiefile|token|gcenode\nsyncBranch: master\n", "credentials?: 'include' | 'omit' | 'same-origin'\n",
    "\tif(a != 3) { panic(a); }\n\tif(b != 3) { panic(b); }\n\n\ts2.a = 7;\n\ts2.b = 11;\n",
    "usage: tool [options]\n\n  --password    the password to use\n  --token       the token of the account\n  --verbose     print more\n",
    "Commands:\n  login     Log in to a registry\n  password  Change the password\n  logout    Log out\n",
    "  pass        Password for remote host\n  user        Username for remote host\n",
    "NAME          TYPE     DATA   AGE\nmy-secret     Opaque   2      3d\nregistry-key  Opaque   1      9d\n",
    "login\npassword\nprofile\nsettings\n", "README.md\nsecrets\ntokens\nsrc\n",
    "| Field | Type |\n|---|---|\n| password | string |\n| token | string |\n",
    "| Input | What it does | Default |\n| --- | --- | --- |\n| `api_key` | The API key. The action takes no other kind of token. | none |\n| `use_x` | `true` uses X. | `false` |\n",
    "suite;pass;fail\na;12;3\nb;14;5\n", "id,name,price\n1,Chair,20\n2,Table,90\n", "SELECT name, email, password FROM users WHERE id = 1;\n",
    "INSERT INTO t (a, b)\nVALUES (1, 2);\n", "The form asks for a name, an email, a password.\nThen, when it is sent, a token comes back.\n",
    # tables that speak of passwords and hold none
    "| Type de compte | Longueur du mot de passe | Renouvellement |\n|---|---|---|\n| Employé | 12 caractères minimum | tous les 180 jours |\n",
    "N° compte\tIntitulé du compte\tDébit\tCrédit\n411000\tClients\t18 420,00\t\n512000\tBanque\t3 890,00\t\n",
    "| Plan | API keys | Phone support |\n|---|---|---|\n| Free | 1 | no |\n| Team | 10 | weekdays |\n| Business | 100 | 24/7 |\n",
    "| Token | Light | Dark |\n|---|---|---|\n| `surface.card` | #FFFFFF | #1F2937 |\n| `focus.pass` | #2563EB | #60A5FA |\n",
    "| Variable | Default | Meaning |\n|---|---|---|\n| `API_TOKEN` | `<your-token>` | create one |\n| `SMTP_PASS` | `REPLACE_ME` | placeholder |\n| `DB_PASSWORD` | `${DB_PASSWORD}` | from the shell |\n",
    "    Column     |          Type          | Nullable\n---------------+------------------------+-----------\n password      | character varying(255) | not null\n phone         | character varying(20)  |\n",
    "| name       | card_text                    | room |\n|------------|------------------------------|------|\n| Pass token | Theatre entry token, bone    |    6 |\n",
    "STATUS   TITLE                   WORKFLOW   BRANCH     ELAPSED\npass     Rotate token docs       ci         main       2m11s\nfail     Card layout on mobile   ci         cards-v2   3m40s\n",
    "pass-cache.service     loaded active running  Password policy cache\ntoken-refresh.service  loaded active exited   Refresh session tokens\nauth-gateway.service   loaded active running  Authentication gateway\n",
    "<form>\n  <table>\n    <tr><th>Password</th><td><input name=\"password\"></td></tr>\n    <tr><th>Token</th><td><input name=\"otp\"></td></tr>\n  </table>\n  <button>Sign in</button>\n</form>\n",
    "A0\t\t<noBreak> 0020\nCA\t\t0045 0302\nCB\t\t0045 0308\nCC\t\t0049 0300\nCD\t\t0049 0301\n",
    "| Token | ID | Logprob |\n|---|---|---|\n| the | 262 | -0.05 |\n| cat | 3797 | -1.2 |\n",
    "| Endpoint | Auth required | API key |\n|---|---|---|\n| /search | yes | optional |\n| /admin | yes | required |\n",
    "| | Password | Security key |\n|---|---|---|\n| Cost | none | $25 |\n| Phishing | weak | strong |\n", "Critère;Mot de passe;Empreinte\nSécurité;moyenne;élevée\nConfort;faible;élevé\n",
    "| Browser | Password manager |\n|---|---|\n| Chrome | built in |\n| Safari | iCloud Keychain |\n", "Pin,Signal,Direction\n1,VCC,in\n2,GND,-\n13,TX,out\n", "Pass\tPrix\tDurée\nJournée\t10 €\t24 h\nSemaine\t45 €\t7 jours\n",
    "| N° carte | Nom | Rareté |\n|---|---|---|\n| 25 | Pikachu | commune |\n| 150 | Mewtwo | rare |\n", "Account number,Description,Type\n1010,Cash,Asset\n2010,Payables,Liability\n",
    "| Field | Required | Rule |\n|---|---|---|\n| email | yes | valid address |\n| password | yes | 12 characters |\n", "file,lines,missed,cover\nauth/password.py,120,3,97%\nauth/token.py,80,10,87%\n",
    "| Case | Password | Expected |\n|---|---|---|\n| empty | (empty) | error |\n| short | too short | error |\n| ok | valid | success |\n",
    "| Secret | Used by | Rotated |\n|---|---|---|\n| STRIPE_KEY | billing | 2026-10-01 |\n| TWILIO_SID | alerts | 2026-11-12 |\n",
    "Method  Path          Auth     Description\nGET     /users        token    List the users\nPOST    /login        none     Get a token\nDELETE  /users/1      token    Remove a user\n",
    "struct passwd;\n#define SUDO_POLICY_PLUGIN     1\n    unsigned int type; /* always SUDO_POLICY_PLUGIN */\n    unsigned int version; /* always SUDO_API_VERSION */\n",
    " password | text |\n city     | text |\n","model User {\n  id        Int      @id\n  password  String\n  token     String?\n  email     String\n}\n",
    "  -p, --password string   Password\n  -u, --username string   Username\n      --host string       Host name\n",
    " -pass val           Passphrase source\n -passin val         Input file pass phrase source\n -k val              Passphrase\n",
    "def f():\n    pass  # TODO\n    return 1\n",
    "\t\tParser/token.o \\\n\t\tParser/myreadline.o \\\n\t\tParser/tokenizer.o\n",
    "token,pos,ner\nada,NN,PER\nruns,VB,O\n",
    "user;Token lifetime;Password expires\nada;24 hours;2026-03-01\nbob;12 hours;2026-04-01\n","user;Password last changed;Password status\nada;2026-01-01;active\nbob;2026-01-02;expired\n","day,password_resets\nmon,12\ntue,31\n",
    "## Password\n- 12 characters\n- one digit\n- no name\n","passwords:\n  min_length: 12\n  max_age: 90\n",
    '{"username":["This field is required."],"password":["This field is required."]}', '{"tokens":["the","cat"],"pos":["DET","NOUN"]}',
    "README.md\nsecrets\ntokens\nsrc\nprod-db-1\n","tokens\ntoken1.txt\ntoken2.txt\n",
    "const labels = {\n  password: 'Password',\n  token: 'Token',\n};\nconst fr = {\n  password: 'Mot de passe',\n  token: 'Jeton',\n};\n",
    "# Passwords, keys\nfoo, bar\n",
    # source code with SQL, JSON and lists in it
    "cur.execute(\"INSERT INTO users (login, password) VALUES (%s, %s)\", (login, password))\n", "INSERT INTO users (login, password) VALUES (:login, :password), ($1, $2), (?, ?);\n",
    '{"fr": {"password": "Mot de passe"}, "en": {"password": "Password"}}\n', '[{"name": "password", "type": "string"}, {"name": "token", "type": "string"}]\n',
    '                    "var", "break", "continue", "if", "elif", "else", "for",\n                    "pass", "return", "match", "while", "remote", "master",\n                    "puppet"),\n',
    "bnfTerm = (\n    (bnfToken | quotedString | optionalTerm | (LPAREN + bnfExpr + RPAREN))\n    + Optional(repSymbol)\n)\n",
    "        .error-col { width: 26%; }\n        .PASS { background-color: #d4edda; }\n        .FAIL { background-color: #f8d7da; }\n",
    "La cotisation CNSS est de 9,18 % depuis 2023, soit 57,375 pour 625,000.\nLe reste, 75,000, est retenu.\n",
])
def test_programs_manuals_and_prose_stay_readable(text):
    """In the profile of the coding plugins; the gateway may keep a doubtful text on the private model."""
    assert plugin(text, "dev") == text


def test_ordinary_tables_reach_the_model_through_the_gateway():
    for text in ("id,name,price\n1,Chair,20\n2,Table,90\n", "id;date;montant;statut\n1;2026-12-01;1200.50;payé\n2;2026-12-05;300;en retard\n",
                 "Compte\tLibellé\tSolde\n4432\tRémunérations dues\t55 962,93\n5141\tBanques\t150 062,18\n", "suite;pass;fail\na;12;3\nb;14;5\n",
                 "| Field | Type |\n|---|---|\n| password | string |\n"):
        assert redact(text)[0] == text


def test_a_column_is_left_alone_only_when_every_row_allows_it():
    """Thirty accounts without a password, thirty PIN codes of a chip: the one below them is still a password."""
    for filler in ("none", "weak", "12", "****", "DB_PASSWORD"):
        text = "user;password\n" + "".join(f"u{i};{filler}\n" for i in range(30)) + "ada;tournesol\n"
        for hide in LAYERS.values():
            assert "tournesol" not in hide(text)
    assert "417" not in plugin("Card number;CVV\n4111111111111111;417\n5500005555555559;981\n", "dev")


def test_a_random_table_never_shows_its_passwords():
    """Titles, widths, separators, quotes, empty lines and the text above, mixed at random."""
    rng, wrong = random.Random(25), []
    secret = ["password", "Mot de passe", "**Password**", "كلمة السر", "كلمة المرور", "user_password", "API key", "Token", "Code PIN", "pwd"]
    others = ["Site", "Ville", "Login", "id", "Date", "type", "case id", "Remarque", "class", "الموقع", "Montant", "from", "Plan"]
    cells = ["Sfax", "12", "2026-12-01", "ada", "pro", "", "N/A", "450,5", "web server", "https://x.tn/a", "فيسبوك"]
    above = ["Bonjour,", "Can you clean this up?", "", "Voici la liste des accès du client :", "مرحبا", "Line one.\nLine two.\nLine three.\nLine four.\nLine five.", "```"]
    for _ in range(3000):
        style, width = rng.choice(["\t", ";", ",", ", ", "|", "spaces", "html", "json"]), rng.randrange(2, 6)
        column, rows, values = rng.randrange(width), [], []
        titles = [rng.choice(secret) if i == column else rng.choice(others) for i in range(width)]
        for _ in range(rng.randrange(2, 7)):
            values.append("".join(rng.choices("bcdfghjklmnpqrstvwxz", k=8)) + rng.choice(["", "7", "!", "$9", ""]))
            rows.append([values[-1] if i == column else rng.choice([c for c in cells if c and "," not in c or style in ("\t", ";", "|", "html")] or ["x"]) for i in range(width)])
        lines = [titles, *rows]
        if style == "|":
            table = [f"| {' | '.join(line)} |" for line in lines]
            table.insert(1, "|---" * width + "|")
        elif style == "spaces":
            wide = [max(len(line[i]) for line in lines) + rng.choice([2, 3, 5]) for i in range(width)]
            table = ["".join((c or "-").ljust(w) for c, w in zip(line, wide)).rstrip() for line in lines]
        elif style == "html":
            table = ["<table>", *("<tr>" + "".join(f"<td>{c}</td>" for c in line) + "</tr>" for line in lines), "</table>"]
        else:
            table = [("\t" if style == "json" else style).join(line) for line in lines]
        text = "\n".join([rng.choice(above), *table] if rng.random() < .6 else table) + rng.choice(["", "\n", "\n\nMerci d'avance"])
        text = json.dumps({"q": text}, ensure_ascii=rng.random() < .5) if style == "json" else text
        for name, hide in (("gateway", LAYERS["gateway"]), ("plugin, dev", LAYERS["plugin, dev"])):
            if left := [v for v in values if v in hide(text)]:
                wrong.append((name, left, text))
    assert not wrong, (len(wrong), wrong[:3])


def test_a_value_hidden_once_stays_hidden_without_its_title():
    """An agent reads users.csv, then runs "grep ada users.csv"."""
    with core.open_vault("s") as vault:
        first, _ = vault.mask("user;password;cin\nada;tournesol77;08452196\nbob;soleil;08452197\n")
    with core.open_vault("s") as vault:
        again, n = vault.mask("ada;tournesol77;08452196")
        assert (again, n) == ("ada;[DM_SECRET_1];[DM_NATID_1]", 2) and "[DM_SECRET_1];[DM_NATID_1]" in first
        assert vault.mask("tournesol779 and xtournesol77")[1] == 0   # another word
        assert vault.mask("[DM_SECRET_1] ada")[0] == "[DM_SECRET_1] ada"
        assert vault.mask("le soleil brille")[1] == 0                  # a password that is an ordinary word is not looked for elsewhere


def test_a_masked_table_can_be_sent_again():
    """The hook holds back a prompt with values in it and gives the masked copy to send in its place."""
    for text, *_ in (*PASTED.values(), *FOUND_BY_A_REVIEWER.values()):
        for profile in ("dev", "full"):
            vault = core.Vault("t")
            masked, _ = vault.mask(text, profile)
            assert vault.mask(masked, profile)[0] == masked and vault.restore(masked)[0] == text
            assert not [value for value in vault.by_tag.values() if "[DM_" in value]


def test_numbers_that_other_things_have_too_are_hidden_under_their_title_only():
    vault = core.Vault("t")
    assert vault.mask("matricule;nom;né le\n100200;Ada;12/05/1990\n100201;Bob;01/02/1991\n")[1] >= 4
    assert vault.mask("size: 100200 bytes, id 100201, on 12/05/1990")[1] == 0


def test_the_claude_code_hooks_and_the_opencode_bridge_hide_tables():
    table = "user\tpassword\nada\ttournesol\nbob\tchocolat\n"
    run = lambda script, event: json.loads(subprocess.run([sys.executable, "-I", str(ROOT / "integrations" / script)], input=json.dumps(event),  # noqa: E731
                                                          capture_output=True, text=True, timeout=60, check=True).stdout)
    out = run("claude-code/hook.py", {"hook_event_name": "PostToolUse", "session_id": "t1", "tool_name": "Bash", "tool_response": {"stdout": table, "stderr": ""}})
    assert out["hookSpecificOutput"]["updatedToolOutput"]["stdout"] == "user\tpassword\nada\t[DM_SECRET_1]\nbob\t[DM_SECRET_2]\n"
    out = run("claude-code/hook.py", {"hook_event_name": "UserPromptSubmit", "session_id": "t2", "prompt": "Range ce tableau :\n" + table})
    assert out["decision"] == "block" and "tournesol" not in json.dumps(out)
    assert run("agent_cli.py", {"op": "mask", "session": "t3", "texts": [table]}) == {"texts": ["user\tpassword\nada\t[DM_SECRET_1]\nbob\t[DM_SECRET_2]\n"], "count": 2}


def test_a_table_keeps_its_shape():
    """A number that runs into the next cell is two values, and the tab between them stays."""
    masked = redact("Réf\tTél\tCIN\nB-x\t98 452 117\t08452196\nB-y\t22 145 789\t08452197\n")[0]
    assert masked == "Réf\tTél\tCIN\nB-x\t[PHONE_1]\t[NATID_1]\nB-y\t[PHONE_2]\t[NATID_2]\n"


def test_a_table_too_large_to_check_is_never_called_clean():
    text = "x;password" + ";b" * 5_000 + "\n" + "y;password\n\n" * 1_000
    assert any(e.type == "UNVERIFIED" for e in detect(text))   # the gateway keeps it on the private model
    with pytest.raises(ValueError):                            # the hooks withhold the output
        core.find(text, "dev")


@pytest.mark.parametrize("piece", ["password;b\n", "password,", "a\tpassword\n", "a  ", "password  x\n", "| password ", "<td>", "<td>password</td>", "\\n", "\\t;", "password | ", ", ", "x;" * 40 + "\n",
                                   "; password (", "password", "\t", " \t", "<tr", "password: x\n", "password / x\n", "password - ", "create table a (", "create table a (b c, ", "insert into a (b) values (",
                                   "insert into a (password) values ('x'),", "insert into a (password) values ('x', f(", "[[\"password\"],", "[[", "\"password\":\"x\",", "\n@@ -1 +1 @@ password", "<b>", "copy a (b) from stdin\n", "[[\"a\"", "[[1,", "insert into " + "a" * 40_000, "insert into " + "a." * 2_000, "create table " + "x" * 300 + " ", "copy " + "ab" * 200 + "\n", "[[1,)", "((null,", "['a', 'b']\n", "[['a', 'b'],\n", "[ ", "([1", "insert into a (password) values (", "insert into a (b) values ((((", "values ('x'),\n", "{'password': 'x'}, ", "> ", "# a;b\n", "'(", "\"password\": [\"x\"], ", "-- ", "insert a (password) values (/* x */", "create table a (password text, b '",
                                   "-;-\n", "----- -----\n",
                                   "'x', ", "insert into "])
def test_no_text_makes_the_reading_of_tables_slow(piece):
    text = (piece * 40_000)[:40_000]
    start = time.perf_counter()
    try:
        core.message_spans(text, "full", [])
    except ValueError:
        pass
    assert time.perf_counter() - start < 3, piece


JSON_TABLES = {   # tables that are values of JSON, not text: name: value
    "lists": {"rows": [["login", "password"], ["ada", "tournesol"], ["bob", "mimosa"]]},
    "titles beside": {"columns": ["login", "password"], "count": 2, "rows": [["ada", "tournesol"], ["bob", "mimosa"]]},
    "records": {"page": 1, "users": [{"id": 7, "login": "ada", "password": "tournesol"}, {"id": 8, "login": "bob", "password": "mimosa", "admin": True}]},
    "one record": {"login": "ada", "password": "tournesol", "note": "mimosa is not one"},
    "two cells, one person": [{"first": "Karim", "last": "Haddad", "login": "ada", "password": "tournesol"}, {"first": "Mohamed", "last": "Trabelsi", "login": "bob", "password": "mimosa"}],
    "two lists of titles": {"notes": ["x", "y"], "columns": ["login", "password"], "rows": [["ada", "tournesol"], ["bob", "mimosa"]]},
    "column by column": {"login": ["ada", "bob"], "password": ["tournesol", "mimosa"]},
    "a quote and a bracket": [["login", "password"], ["ada", 'tournesol"]\\'], ["bob", "mimosa"]],
}


@pytest.mark.parametrize("value", JSON_TABLES.values(), ids=JSON_TABLES)
def test_tables_that_are_values_of_json(value):
    vault = core.Vault("t")
    masked, n = core.mask_value(value, vault)
    assert n and "tournesol" not in json.dumps(masked)
    assert "ada" in json.dumps(masked) and ("mimosa" in json.dumps(masked)) == ("note" in value)
    assert core.walk(masked, vault.restore)[0] == value
    assert core.mask_value(masked, vault) == (masked, 0)


@pytest.mark.parametrize("value", [None, True, 3, "a", [], {}, [[], []], [1, 2], ["login", "password"], {"password": None}, {"x": [{}, {}]}, [[1, None], [True, 2.5]],
                                   {"stdout": "a\tb\n", "stderr": "", "interrupted": False}, [["type", "count"], ["password", 3], ["token", 412]]])
def test_other_values_of_json_stay_as_they_are(value):
    assert core.mask_value(value, core.Vault("t")) == (value, 0)


def test_a_value_named_like_a_placeholder_is_not_masked_from_the_inside():
    vault = core.Vault("t")
    vault.mask("user;password\nada;SECRET_1\nbob;DM_SECRET_2x")
    assert vault.mask("see [DM_SECRET_1]") == ("see [DM_SECRET_1]", 0)


@every_layer
@pytest.mark.parametrize("text", [
    '[["الحقل", "النوع", "إجباري"], ["الاسم", "نص", true], ["كلمة السر", "نص مشفّر", true]]',
    "type;count\npassword;312\ntoken;42",
    "\ttype Diagnostic struct {\n\t\tPos      token.Pos\n\t\tCategory string // optional\n\t\tMessage  string\n\t}\n",
    "self.addheaders = [('User-agent', version)]\nuser, pw = find(realm, host)\nif pw is not None:\n    raw = (user, pw)\n    return open(req, timeout=3)\n",
    "re.compile(r'realm=([\"\\']?)([^\"\\']*)')\nuser, pw = pair\nlogin(user, pw)\n",
])
def test_rows_of_programs_that_hold_no_value(hide, text):
    assert hide(text) == text


def test_what_follows_the_rows_of_a_program_is_no_row():
    for text in ("INSERT INTO users (password, login) VALUES ('tournesol','ada'), ('chocolat','bob');\nCOMMIT;\n", 'data = [["password","login"],["tournesol","ada"],["chocolat","bob"]];\nrun(data)\n'):
        masked = core.Vault("t").mask(text, "full")[0]
        assert T not in masked and (masked.endswith(");\nCOMMIT;\n") or masked.endswith("]];\nrun(data)\n")), masked


def test_many_records_of_json_do_not_make_the_plugin_slow():
    value = [{"id": i, "login": f"user{i}", "password": f"Pw{i}!{i * 7919 % 1000}", "note": f"row {i}"} for i in range(3_000)]
    vault, start = core.Vault("t"), time.perf_counter()
    masked, _ = core.mask_value(value, vault)
    assert time.perf_counter() - start < 20
    assert all(row["password"].startswith("[DM_SECRET_") for row in masked) and core.walk(masked, vault.restore)[0] == value


@pytest.mark.parametrize("event", ["PostToolUse", "UserPromptSubmit"])
def test_a_plugin_that_cannot_start_shows_nothing(tmp_path, event):
    """A Python that is too old, for example."""
    hook = tmp_path / "integrations" / "claude-code" / "hook.py"
    hook.parent.mkdir(parents=True)
    hook.write_text((ROOT / "integrations/claude-code/hook.py").read_text(encoding="utf-8"), encoding="utf-8")   # without the rest
    done = subprocess.run([sys.executable, "-I", str(hook)], input=json.dumps({"hook_event_name": event, "prompt": "x", "tool_response": {"type": "text", "stdout": "tournesol"}}), capture_output=True, text=True)
    assert "tournesol" not in done.stdout and (("withheld" in done.stdout and done.returncode == 0) if event == "PostToolUse" else done.returncode == 2)
