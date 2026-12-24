#!/usr/bin/env python3
import json, os, re, urllib.request
USER = "jeetchoudharidev"
README = "README.md"
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
PRIORITY = ["DSA-GPT","document-copilot","OceanWatch","wallet-risk-scorer","cloud-incident-tracker","quick-comment-analyzer-chromeextension","ComplianceAudito","Farmmate"]
MAX_PROJECTS = 8

def fetch_repos():
    headers = {"Accept":"application/vnd.github+json","User-Agent":"profile-readme-updater"}
    token = os.getenv("GITHUB_TOKEN")
    if token: headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=updated", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response: return json.loads(response.read())

def main():
    with open(README, encoding="utf-8") as f: text = f.read()
    if START not in text or END not in text: raise SystemExit("README markers missing; aborting.")
    repos = fetch_repos()
    by_name = {r["name"]:r for r in repos}
    chosen = [by_name[n] for n in PRIORITY if n in by_name and not by_name[n].get("archived") and by_name[n].get("size",0)>0]
    for r in repos:
        if len(chosen)>=MAX_PROJECTS: break
        if r["name"]==USER or r.get("archived") or r.get("fork") or r.get("size",0)==0 or r in chosen: continue
        chosen.append(r)
    cards=[]
    for r in chosen[:MAX_PROJECTS]:
        name = r["name"].replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        desc = (r.get("description") or "No repository description added yet.").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        lang = r.get("language") or "Not specified"
        cards.append(f'<td width="50%" valign="top">\n<h3><a href="{r["html_url"]}">{name}</a></h3>\n<p>{desc}</p>\n<sub>{lang} · ★ {r.get("stargazers_count",0)} · Updated {str(r.get("pushed_at",""))[:10]}</sub><br/><a href="{r["html_url"]}">VIEW REPOSITORY →</a></td>')
    rows=[]
    for i in range(0,len(cards),2):
        rows.append("<tr>\n"+cards[i]+("\n"+cards[i+1] if i+1<len(cards) else '<td width="50%"></td>')+"\n</tr>")
    section="<table>\n"+"\n".join(rows)+"\n</table>" if rows else "_No public repositories found._"
    updated=re.sub(re.escape(START)+r".*?"+re.escape(END),START+"\n"+section+"\n"+END,text,count=1,flags=re.S)
    if updated != text:
        with open(README,"w",encoding="utf-8") as f: f.write(updated)
        print("Profile projects refreshed.")
    else: print("README already current.")
if __name__=="__main__": main()
