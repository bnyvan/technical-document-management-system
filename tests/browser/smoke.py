from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__("os").environ.get("CHROMIUM_PATH"),args=['--no-sandbox']); page=b.new_page(viewport={'width':1440,'height':900}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def login(user):
  page.get_by_placeholder('Username').fill(user);page.get_by_placeholder('Password').fill('123456');page.get_by_role('button',name='Sign in').click();page.get_by_role('heading',name='Dashboard',exact=True).wait_for()
 def nav(name):
  page.locator('#nav').get_by_role('button',name=name,exact=True).click()
 def click(name): page.get_by_role('button',name=name,exact=True).click()
 def msg(text): page.locator('#message').get_by_text(text,exact=False).wait_for()
 page.goto(__import__('os').environ.get('TDMS_BROWSER_URL','http://127.0.0.1:8001'));login('engineer');nav('Documents');page.get_by_placeholder('Document number').fill('UI-TEST-001');page.get_by_placeholder('Document title').fill('Browser regression test');click('Create document');msg('Document created');page.get_by_label('Working file').set_input_files(str(Path('samples/DWG-001_Rev_A.pdf').resolve()));click('Upload file');msg('Working file saved');click('Submit for review');msg('completed successfully');click('Logout');login('reviewer');nav('Documents');click('Open document');page.get_by_text('Require signature',exact=False).wait_for();click('Save policy');msg('Policy saved');click('Approve & check in original');msg('completed successfully');click('Release revision');msg('completed successfully');click('Logout');login('engineer');nav('Documents');click('Open document');click('Check out & create revision');msg('completed successfully');page.get_by_placeholder('Revision notice: change, reason, impact, effective timing').fill('Updated dimensions; no interface impact; effective after release');click('Save revision notice');msg('Revision notice saved');click('Submit for review');msg('completed successfully');
 for name in ['Dashboard','Documents','My Workspace','Active Storage','Controlled Original Vault','Revision Management','Archive Master Management','Historic Archive','Signature Management','Original Migration','Audit Logs']:
  nav(name);page.locator('#view h1').wait_for();page.wait_for_timeout(180);assert not page.locator('#message.error').inner_text() if page.locator('#message.error').count() else True
  assert page.locator('#view h1').bounding_box()['y']<150,(name,page.locator('#view h1').bounding_box())
 assert not errors,errors
 print('Browser: create, upload, submit, policy, approve, release, revise, notice, resubmit, 11 navigation pages and top alignment passed');b.close()
