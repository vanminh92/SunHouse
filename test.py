import subprocess,tempfile,shutil,time,os,sys
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 for f in ['run.py','SunHouse_QuanLyNoiBo.html']:shutil.copy(f,tmp)
 proc=subprocess.Popen([sys.executable,'run.py'],cwd=tmp,env=dict(os.environ,BROWSER='true'),stderr=subprocess.DEVNULL)
 try:
  b=pw.chromium.launch(args=['--no-sandbox'])
  assert proc.poll() is None
  p=b.new_page();p.on('pageerror',lambda e:print('ERROR',e));p.goto('http://127.0.0.1:8765/')
  e=p.evaluate
  def run(x):return e('()=>{'+x+'}')
  run("""window.sign=id=>{logout();fillDemo(id);login();for(let code of rights[current().role])go(code)};
  window.put=o=>Object.entries(o).forEach(([k,v])=>{if(typeof v==='boolean')$(k).checked=v;else $(k).value=v});
  ['quanly','kho','dichvu','banhang'].forEach(sign);go('02');newInvoice();put({invpaid:0,invmethod:'Tiền mặt',invpid:'SP001',invqty:1});addLine();fillPaid();reviewInvoice();completeInvoice(draft().id)""")
  print(e('[state.products[0].stock,$("toast").innerText]'))
  assert e('state.products[0].stock===23')
  run("""sign('kho');go('04');put({rlot:'L1',rsource:'N1',rpid:'SP001',rnote:'Thiếu giấy'});receive();receiptDetail('PN0001');put({newdoc:'CT1'});attachDoc('PN0001')""")
  assert e('state.products[0].stock===23&&state.receipts[0].doc==="CT1"')
  run("""put({radd:1,raddverify:true,raddnote:'ok'});receiptUpdate('PN0001');sign('dichvu');go('10');chooseWarrantyInvoice('HD0001');put({wline:'SP001',wdevice:'A',wname:'An',wphone:'0901234567',wfault:'Lỗi',wcondition:'Cũ',wbasis:'HD',wverified:true});createWarranty();go('11');
  window.step=()=>{warrantyUpdateDetail('BH0001');put({wevidence:'ok',wresult:'ok',wok:true});if($('unit'))put({unit:'TTBH'});if($('wrecipient'))put({wrecipient:'An',wrecipientok:true})};
  step();updateWarranty('BH0001');step();progressOnly('BH0001');step();updateWarranty('BH0001');step();updateWarranty('BH0001')""")
  assert e('state.warranties[0].stage===2')
  run("progressOnly('BH0001');step();updateWarranty('BH0001')")
  p.reload();assert e('state.products[0].stock===24&&state.warranties[0].stage===3')
  print('PASS')
 finally:proc.terminate();proc.wait()
