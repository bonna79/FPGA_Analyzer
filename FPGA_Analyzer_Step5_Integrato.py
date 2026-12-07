#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FPGA Analyzer Integrato — Step 1–5. Sorgente Python autonomo.
Motori originali mantenuti in namespace separati; file HDL didattici incorporati.
Avvio: python3 FPGA_Analyzer_Step5_Integrato.py
Autotest: python3 FPGA_Analyzer_Step5_Integrato.py --selftest
"""
import argparse, ast, collections, contextlib, csv, datetime, hashlib, json
import math, os, pathlib, queue, random, re, shutil, statistics, subprocess
import sys, tempfile, threading, traceback, types, urllib.request, functools
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

# Temporary directory contains only built-in educational HDL, never user RTL.
_assets = tempfile.TemporaryDirectory(prefix='fpga_integrato_')
_asset_root = Path(_assets.name)
_default_results = Path.home() / 'Documents' / 'FPGA_Analyzer_Integrato'

def _embedded_module(name, source):
    module = types.ModuleType(name)
    module.__file__ = str(_asset_root / (name + '.py'))
    sys.modules[name] = module
    exec(compile(source, '<embedded '+name+'>', 'exec'), module.__dict__)
    return module

_asset = _asset_root / 'controls/controls.v'
_asset.parent.mkdir(parents=True, exist_ok=True)
_asset.write_text("// Original educational non-cryptographic controls.\nmodule counter32(input clk, rst, en, output reg [31:0] q);\nalways @(posedge clk) if (rst) q<=0; else if(en) q<=q+1;\nendmodule\nmodule crc32_step(input [31:0] state, input [7:0] data, output reg [31:0] result);\ninteger i; reg [31:0] c;\nalways @* begin\n c=state;\n for(i=0;i<8;i=i+1) begin\n   if(c[0]^data[i]) c=(c>>1)^32'hEDB88320; else c=c>>1;\n end\n result=c;\nend\nendmodule\nmodule mixer32(input [31:0] a,b,c,d, output [31:0] q);\nassign q=((a+b)^{c[15:0],c[31:16]})+d;\nendmodule\nmodule muxbank(input [127:0] a,b,input sel,output [127:0] q);\nassign q=sel? a:b;\nendmodule\nmodule lfsr32(input clk,rst,en,output reg [31:0] q);\nalways @(posedge clk) if(rst) q<=32'h1; else if(en) q<={q[30:0],q[31]^q[21]^q[1]^q[0]};\nendmodule\nmodule parity128(input [127:0] a,output q);\nassign q=^a;\nendmodule\n", encoding="utf-8")
_asset = _asset_root / 'controls_extra.v'
_asset.parent.mkdir(parents=True, exist_ok=True)
_asset.write_text("// Original educational benchmark controls; no proprietary logic.\nmodule alu32(input [31:0] a,b,input [2:0] op,output reg [31:0] y);\nalways @* case(op)\n0:y=a+b; 1:y=a-b; 2:y=a&b; 3:y=a|b;\n4:y=a^b; 5:y=a<<b[4:0]; 6:y=a>>b[4:0]; default:y={31'b0,a<b};\nendcase\nendmodule\nmodule multiply16(input clk,input [15:0] a,b,output reg [31:0] y);\nalways @(posedge clk) y<=a*b;\nendmodule\nmodule mem_controller(input clk,rst,req,write_req,ready,input [23:0] address,input [31:0] din,mem_din,\noutput reg busy,mem_we,mem_valid,done,output reg [23:0] mem_addr,output reg [31:0] mem_dout,dout);\nreg [1:0] state;\nalways @(posedge clk) begin\nif(rst) begin state<=0;busy<=0;mem_we<=0;mem_valid<=0;done<=0;mem_addr<=0;mem_dout<=0;dout<=0;end\nelse begin done<=0;case(state)\n0: if(req) begin busy<=1;mem_addr<=address;mem_dout<=din;mem_we<=write_req;mem_valid<=1;state<=1;end\n1: if(ready) begin dout<=mem_din;mem_valid<=0;mem_we<=0;state<=2;end\n2: begin busy<=0;done<=1;state<=0;end\ndefault: state<=0;endcase end end\nendmodule\nmodule fifo8x16(input clk,rst,push,pop,input [15:0] din,output [15:0] dout,output empty,full);\nreg [15:0] mem[0:7];reg [2:0] r,w;reg [3:0] count;\nassign empty=(count==0);assign full=(count==8);assign dout=mem[r];\nwire wr=push&&!full;wire rd=pop&&!empty;\nalways @(posedge clk) begin if(rst) begin r<=0;w<=0;count<=0;end else begin\nif(wr) begin mem[w]<=din;w<=w+1'b1;end\nif(rd) r<=r+1'b1;\ncase({wr,rd}) 2'b10:count<=count+1'b1;2'b01:count<=count-1'b1;default:count<=count;endcase\nend end\nendmodule\n", encoding="utf-8")
_asset = _asset_root / 'xtea_reference.v'
_asset.parent.mkdir(parents=True, exist_ok=True)
_asset.write_text("// Independent educational implementation of standard XTEA encryption (32 rounds).\n// Not a licensed core; no license or hardware identifier is processed.\nmodule xtea_reference(input clk,rst,start,input [63:0] block_in,input [127:0] key,\n output reg busy,done,output [63:0] block_out);\nreg [31:0] a,b,sum;reg [127:0] k;reg [5:0] rounds;reg phase;\nfunction [31:0] word;\ninput [127:0] kk;input [1:0] idx;\nbegin case(idx) 0:word=kk[127:96];1:word=kk[95:64];2:word=kk[63:32];3:word=kk[31:0];endcase end\nendfunction\nassign block_out={a,b};\nalways @(posedge clk) begin\n if(rst) begin a<=0;b<=0;sum<=0;k<=0;rounds<=0;phase<=0;busy<=0;done<=0;end\n else begin done<=0;\n if(!busy && start) begin a<=block_in[63:32];b<=block_in[31:0];k<=key;sum<=0;rounds<=0;phase<=0;busy<=1;end\n else if(busy) begin\n  if(!phase) begin a<=a+((((b<<4)^(b>>5))+b)^(sum+word(k,sum[1:0])));sum<=sum+32'h9e3779b9;phase<=1;end\n  else begin b<=b+((((a<<4)^(a>>5))+a)^(sum+word(k,sum[12:11])));phase<=0;rounds<=rounds+1'b1;\n   if(rounds==31) begin busy<=0;done<=1;end\n  end\n end end\nend\nendmodule\n", encoding="utf-8")

# ===== Motore originale: fpga_crypto_analyzer =====
_embedded_module('fpga_crypto_analyzer', r'''#!/usr/bin/env python3
"""Read-only lexical inventory of flattened Verilog netlists; not a crypto detector."""
import argparse
import collections
import csv
import ast
import datetime
import hashlib
import json
import pathlib
import re
import sys
import threading
import queue

VERSION = '1.1'
EXTENSIONS = {'.v', '.sv', '.vh', '.svh'}
TOKENS = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*|\*/')
DECL = re.compile(r'^\s*(wire|reg|logic|input|output|inout)\b\s*(?:(?:wire|reg|logic|signed|unsigned)\s+)*(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*([\w$]+)(?:\s*\[\s*(\d+)\s*:\s*(\d+)\s*\])?')
BLOCK = re.compile(r'^\s*(RBF_[A-Za-z0-9_]+)\s+(?:#\s*\(|[\w$]+\s*\()')
OPS = re.compile(r'~\^|\^~|\^|<<<|>>>|<<|>>|\+\+|--|\+|-|&&|\|\||&|\||~|\?')
NUM = re.compile(r"(?:\d+)?'[sS]?[bBoOdDhH][0-9a-fA-F_xXzZ?]+|\b\d+\b")
NAME = re.compile(r'(?<![A-Za-z0-9])(?:AES(?:128|192|256)?|CMAC|HMAC|SHA(?:1|224|256|384|512)?|MD5|XTEA|TEA|LFSR|FEISTEL)(?![A-Za-z0-9])', re.I)
HW = re.compile(r'(?<![A-Za-z0-9])(?:CHIPID|CHIP_ID|HPS|FPGA2SDRAM)(?![A-Za-z0-9])', re.I)
ALWAYS = re.compile(r'^\s*always(?:_ff|_comb|_latch)?\b')
ASSIGN = re.compile(r'^\s*assign\b')
CLOCK = re.compile(r'\b(?:posedge|negedge)\b')
MODULE = re.compile(r'^\s*module\b')


def strip_comments(line, inside):
    out = []
    i = 0
    while i < len(line):
        if inside:
            end = line.find('*/', i)
            if end < 0: return ''.join(out), True
            i = end + 2
            inside = False
            out.append(' ')
        else:
            m = TOKENS.search(line, i)
            if not m:
                out.append(line[i:]); break
            out.append(line[i:m.start()]); tok = m.group()
            if tok.startswith('//'): break
            if tok == '/*': inside = True
            # strings are intentionally excluded from lexical evidence
            out.append(' '); i = m.end()
    return ''.join(out), inside


def paths_for(entries):
    result = set()
    for item in entries:
        p = pathlib.Path(item).expanduser().resolve()
        if p.is_dir():
            result.update(x.resolve() for x in p.rglob('*') if x.is_file() and x.suffix.lower() in EXTENSIONS)
        elif p.is_file() and p.suffix.lower() in EXTENSIONS: result.add(p)
        else: raise ValueError(f'File o cartella RTL non valido: {p}')
    return sorted(result)


def analyze(path, progress=lambda n: None, cancelled=lambda: False):
    p = pathlib.Path(path)
    before = p.stat()
    sha = hashlib.sha256()
    counts, widths, blocks, ops, names, hw, mem = [collections.Counter() for _ in range(7)]
    opaque = []
    inside = False
    total = 0
    with p.open('rb') as f:
        for ln, raw in enumerate(f, 1):
            sha.update(raw); total += len(raw); counts['righe'] += 1
            if ln % 4096 == 0:
                if cancelled(): raise InterruptedError('Analisi annullata')
                progress(total)
            s = raw.decode('utf-8', errors='replace')
            if 'Unmodelled driver blocks' in s and s.lstrip().startswith('//'):
                opaque.append(s.strip()[:4000])
            if inside or '//' in s or '/*' in s or '"' in s:
                s, inside = strip_comments(s, inside)
            if not s.strip(): continue
            counts['righe_codice'] += 1
            if MODULE.match(s): counts['moduli'] += 1
            if re.match(r'^\s*endmodule\b', s): counts['endmodule'] += 1
            if ALWAYS.match(s):
                counts['always'] += 1
                if CLOCK.search(s): counts['always_edge'] += 1
            if ASSIGN.match(s): counts['assign'] += 1
            m = DECL.match(s)
            if m:
                kind, a, b, _, c, d = m.groups(); counts['dich_'+kind] += 1
                width = abs(int(a)-int(b))+1 if a is not None else 1
                widths[f'{kind}:{width}'] += 1
                if c is not None:
                    counts['array_dichiarati'] += 1
                    mem[f'{width} bit x {abs(int(c)-int(d))+1}'] += 1
            m = BLOCK.match(s)
            if m: blocks[m.group(1)] += 1
            # count only textual operators, not gates; strip declaration ranges and literals
            if ASSIGN.match(s) or ALWAYS.match(s):
                expr = NUM.sub(' ', s)
                ops.update(OPS.findall(expr))
            upper=s.upper()
            if any(k in upper for k in ('AES','CMAC','HMAC','SHA','MD5','TEA','LFSR','FEISTEL')):
                names.update(m.group().upper() for m in NAME.finditer(s))
            if any(k in upper for k in ('CHIPID','CHIP_ID','HPS','FPGA2SDRAM')):
                hw.update(m.group().upper() for m in HW.finditer(s))
    after = p.stat()
    if (before.st_size,before.st_mtime_ns) != (after.st_size,after.st_mtime_ns):
        raise ValueError(f'File cambiato durante la lettura: {p}')
    progress(total)
    return dict(file=str(p), group=classify(p), license='Non verificata', bytes=total, sha256=sha.hexdigest(), counts=dict(counts), widths=dict(widths), arrays=dict(mem), blocks=dict(blocks), operators=dict(ops), algorithm_names=dict(names), interface_names=dict(hw), unmodelled=opaque, unterminated_comment=inside)


def classify(path):
    n=pathlib.Path(path).name.lower()
    if n.startswith('recps15'): return 'Jotego CPS1.5 (riferimento)'
    if n.startswith('recps2'): return 'Jotego CPS2 (riferimento)'
    if n.startswith(('bublbobl_', 'kikikai_')): return 'Coin-Op Taito (attribuzione utente)'
    if n.startswith(('ssf2t_', 'xmvsf_', 'vhunt2_', 'choko_', 'sfa3_')): return 'Coin-Op CPS2 (attribuzione utente)'
    if re.match(r'^[a-z0-9]+_mister_20261202_rtl', n): return 'Coin-Op CPS1/CPS1.5 (attribuzione utente)'
    return 'Non classificato'


def annotate_duplicates(results):
    seen={}
    for r in results:
        r['duplicate_of']=seen.get(r['sha256'])
        seen.setdefault(r['sha256'],r['file'])
    return results


def export_rows(results):
    for r in annotate_duplicates(results):
        c=r['counts']; lines=c.get('righe',0)
        yield dict(file=pathlib.Path(r['file']).name, gruppo=r['group'], licenza=r['license'], byte=r['bytes'], sha256=r['sha256'], duplicato_di=pathlib.Path(r['duplicate_of']).name if r['duplicate_of'] else '', righe=lines, moduli=c.get('moduli',0), endmodule=c.get('endmodule',0), always=c.get('always',0), assign=c.get('assign',0), array=c.get('array_dichiarati',0), istanze_rbf=sum(r['blocks'].values()), always_per_1000=round(1000*c.get('always',0)/max(lines,1),2), assign_per_1000=round(1000*c.get('assign',0)/max(lines,1),2), avviso_blocchi_non_modellati=bool(r['unmodelled']), moduli_bilanciati=c.get('moduli',0)==c.get('endmodule',0), algoritmo='Non determinato')


def save_csv(path, results):
    p=pathlib.Path(path)
    if p.suffix.lower()!='.csv': raise ValueError('Estensione report non valida')
    rows=list(export_rows(results))
    if not rows: raise ValueError('Nessun risultato')
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';'); w.writeheader(); w.writerows(rows)


def format_report(results):
    annotate_duplicates(results)
    unique=[r for r in results if not r['duplicate_of']]
    out = ['FPGA Cryptographic Analyzer '+VERSION, datetime.datetime.now().astimezone().isoformat(timespec='seconds'), 'ANALISI STATICA IN SOLA LETTURA', '', 'I conteggi sono lessicali, non un riconoscimento di algoritmi o una ricostruzione delle porte.', 'Non si distingue la crittografia originale CPS2 dal DRM sulla base di statistiche aggregate.', 'I nomi mancanti non escludono un algoritmo; operatori e larghezze non sono prove.', 'Non si verifica la telemetria, la funzionalita o la direzione dei flussi hardware.', 'Non vengono letti file di licenza, estratti segreti o modificati RTL.', '', 'CONFRONTO (conteggi assoluti)', 'file | righe | always | assign | array | RBF_*']
    for r in results:
        c=r['counts']; out.append(f"{pathlib.Path(r['file']).name} | {c.get('righe',0)} | {c.get('always',0)} | {c.get('assign',0)} | {c.get('array_dichiarati',0)} | {sum(r['blocks'].values())}")
    out += ['', f'File ricevuti: {len(results)} | univoci SHA-256: {len(unique)} | duplicati: {len(results)-len(unique)}', 'Gruppi per nome file e provenienza dichiarata, non verifica della licenza:']
    for group,n in sorted(collections.Counter(r['group'] for r in unique).items()): out.append(f'  {group}: {n}')
    out += ['', 'NORMALIZZAZIONE PER 1000 RIGHE (non equivale a equivalenza circuitale)']
    for row in export_rows(results): out.append(f"{row['file']} | always: {row['always_per_1000']} | assign: {row['assign_per_1000']} | duplicato: {row['duplicato_di'] or 'no'}")
    if results:
        shared=set(results[0]['blocks'])
        for r in results[1:]: shared &= set(r['blocks'])
        out+=['', 'Tipi di blocco RBF_* comuni: '+(', '.join(sorted(shared)) or 'nessuno'), 'La comunanza del tipo non dimostra equivalenza funzionale.']
    for r in results:
        out += ['', '='*72, r['file'], f"Byte: {r['bytes']} | SHA-256: {r['sha256']}"]
        for key,label in [('counts','Istruzioni e dichiarazioni'),('widths','Larghezze dichiarate (solo intervalli numerici)'),('arrays','Array dichiarati (non necessariamente RAM fisica)'),('blocks','Istanze RBF_* riconosciute'),('operators','Operatori testuali su righe assign/always (non numero di porte)'),('algorithm_names','Nomi espliciti di famiglie crittografiche'),('interface_names','Nomi espliciti di interfacce hardware')]:
            out.append(label+':')
            out.extend(f'  {k}: {v}' for k,v in sorted(r[key].items()))
            if not r[key]: out.append('  nessuno rilevato')
        out+=['Avvisi del generatore:'] + (r['unmodelled'] or ['  nessun avviso corrispondente trovato'])
        if r['unterminated_comment']: out.append('ATTENZIONE: commento non chiuso')
        out.append('Classificazione algoritmo: NON DETERMINABILE da questi indicatori.')
    out += ['', 'RIFERIMENTI DIDATTICI', 'AES: blocco 128 bit; XOR e sostituzioni (NIST FIPS 197).', 'SHA/HMAC: operazioni logiche, rotazioni e somme in molte implementazioni.', 'LFSR: registri a scorrimento e retroazione; non prova di crittografia.', 'CPS2: crittografia arcade originaria documentata in MAME.', 'https://csrc.nist.gov/pubs/fips/197/final', 'https://github.com/mamedev/mame/blob/master/src/mame/capcom/cps2crypt.cpp', '', 'Limiti: parser lessicale orientato a rbf2src, non parser Verilog completo; dichiarazioni multiple, intervalli parametrizzati, espressioni multilinea e istanze non RBF_* possono essere sottostimate.']
    return '\n'.join(out)+'\n'


def save_report(path, data, json_mode=False):
    # Exclusive creation; never overwrite any existing file or RTL.
    p = pathlib.Path(path)
    if p.suffix.lower() != ('.json' if json_mode else '.txt'):
        raise ValueError('Estensione report non valida')
    annotate_duplicates(data)
    with p.open('x',encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2)+'\n' if json_mode else format_report(data))


def gui(parent=None):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = parent if parent is not None else tk.Tk()
    if parent is None:
        root.title('FPGA Cryptographic Analyzer 1.1 — sola lettura'); root.geometry('1050x720'); root.minsize(720,500)
    files=[]; results=[]; events=queue.Queue(); stop=threading.Event(); running=False
    top=ttk.Frame(root,padding=12); top.pack(fill='x')
    ttk.Label(top,text='FPGA Cryptographic Analyzer 1.1',font=('TkDefaultFont',18,'bold')).pack(anchor='w')
    ttk.Label(top,text='Inventario strutturale e confronto RTL • nessuna modifica dei circuiti').pack(anchor='w',pady=(4,8))
    bar=ttk.Frame(top); bar.pack(fill='x')
    listing=tk.Listbox(root,height=5,selectmode='extended'); listing.pack(fill='x',padx=12)
    status=tk.StringVar(value='Aggiungi file Verilog o una cartella.'); ttk.Label(root,textvariable=status).pack(fill='x',padx=12,pady=5)
    progress=ttk.Progressbar(root,maximum=100); progress.pack(fill='x',padx=12)
    frame=ttk.Frame(root,padding=12); frame.pack(fill='both',expand=True)
    text=tk.Text(frame,wrap='none',state='disabled',font=('TkFixedFont',11)); y=ttk.Scrollbar(frame,orient='vertical',command=text.yview); x=ttk.Scrollbar(frame,orient='horizontal',command=text.xview); text.configure(yscrollcommand=y.set,xscrollcommand=x.set); y.pack(side='right',fill='y'); x.pack(side='bottom',fill='x'); text.pack(fill='both',expand=True)
    def refresh():
        listing.delete(0,'end')
        for p in files: listing.insert('end',str(p))
    def add(items):
        try: files[:]=sorted(set(files)|set(paths_for(items))); refresh()
        except Exception as e: messagebox.showerror('Errore',str(e))
    def remove():
        for idx in reversed(listing.curselection()): del files[idx]
        refresh()
    def write(s):
        text.configure(state='normal'); text.delete('1.0','end'); text.insert('1.0',s); text.configure(state='disabled')
    def worker(snapshot):
        try:
            total=sum(p.stat().st_size for p in snapshot); done=0; found=[]
            for i,p in enumerate(snapshot):
                events.put(('status',f'File {i+1}/{len(snapshot)}: {p.name}'))
                if stop.is_set(): raise InterruptedError('Analisi annullata')
                r=analyze(p,lambda n:events.put(('progress',100*(done+n)/max(total,1))),stop.is_set)
                found.append(r); done+=r['bytes']
            events.put(('done',found))
        except Exception as e: events.put(('error',str(e)))
    def start():
        nonlocal running
        if not files or running: return
        results.clear(); write('Analisi in corso…'); progress['value']=0; stop.clear(); running=True; buttons_state(); threading.Thread(target=worker,args=(files.copy(),),daemon=True).start()
    def export(mode):
        if not results: return
        ext='.'+mode
        p=filedialog.asksaveasfilename(defaultextension=ext,filetypes=[('Report', '*'+ext)],initialfile='analisi_fpga'+ext)
        if p:
            try:
                if mode=='csv': save_csv(p,results)
                else: save_report(p,results,mode=='json')
                status.set('Report salvato: '+p)
            except FileExistsError: messagebox.showerror('File esistente','Scegli un nome nuovo: nessun file viene sovrascritto.')
            except Exception as e: messagebox.showerror('Errore',str(e))
    def buttons_state():
        for b in (addfile,addfolder,removebtn,runbtn): b.configure(state='disabled' if running else 'normal')
        cancelbtn.configure(state='normal' if running else 'disabled')
        for b in (txtbtn,jsonbtn,csvbtn): b.configure(state='normal' if results and not running else 'disabled')
    def poll():
        nonlocal running
        try:
            while True:
                typ,val=events.get_nowait()
                if typ=='progress': progress['value']=val
                elif typ=='status': status.set(val)
                elif typ=='done': results[:]=val; running=False; progress['value']=100; write(format_report(results)); status.set(f'Analisi completata: {len(results)} file. Algoritmo non determinato.'); buttons_state()
                elif typ=='error': running=False; status.set(val); write(val); buttons_state()
        except queue.Empty: pass
        root.after(100,poll)
    addfile=ttk.Button(bar,text='Aggiungi RTL',command=lambda:add(filedialog.askopenfilenames(filetypes=[('Verilog','*.v *.sv *.vh *.svh'),('Tutti','*')]))); addfolder=ttk.Button(bar,text='Aggiungi cartella',command=lambda:add([p] if (p:=filedialog.askdirectory()) else [])); removebtn=ttk.Button(bar,text='Rimuovi dalla lista',command=remove); runbtn=ttk.Button(bar,text='Analizza',command=start); cancelbtn=ttk.Button(bar,text='Annulla',command=stop.set); txtbtn=ttk.Button(bar,text='Esporta TXT',command=lambda:export('txt')); jsonbtn=ttk.Button(bar,text='Esporta JSON',command=lambda:export('json'))
    csvbtn=ttk.Button(bar,text='Esporta CSV',command=lambda:export('csv'))
    for b in (addfile,addfolder,removebtn,runbtn,cancelbtn,txtbtn,jsonbtn,csvbtn): b.pack(side='left',padx=2)
    buttons_state(); root.after(100,poll)
    if parent is not None:
        return {'busy': lambda: running, 'cancel': stop.set}
    if '--gui-smoke-test' in sys.argv: root.after(250,root.destroy)
    root.mainloop()


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('rtl',nargs='*'); ap.add_argument('--report'); ap.add_argument('--json'); ap.add_argument('--csv'); ap.add_argument('--gui-smoke-test',action='store_true',help=argparse.SUPPRESS); args=ap.parse_args(argv)
    if not args.rtl: gui(); return
    try:
        files=paths_for(args.rtl)
        if not files: raise ValueError('Nessun RTL trovato')
        results=[]
        for p in files:
            print('Analisi: '+str(p),file=sys.stderr); results.append(analyze(p))
        annotate_duplicates(results)
        if args.report: save_report(args.report,results)
        if args.json: save_report(args.json,results,True)
        if args.csv: save_csv(args.csv,results)
        if not (args.report or args.json or args.csv): print(format_report(results),end='')
    except (OSError,ValueError,InterruptedError) as e: ap.exit(1,str(e)+'\n')

if __name__=='__main__': main()
''')

# ===== Motore originale: step2 =====
_embedded_module('step2', (
    '#!/usr/bin/env python3\n'
    '"""Offline reproducible benchmark of lexical recognition, not algorithm identification."""\n'
    'import argparse, datetime, json, pathlib, tempfile, urllib.request, re\n'
    'from fpga_crypto_analyzer import analyze\n'
    '\n'
    '# Original, deliberately small illustrative components, not complete cryptographic engines.\n'
    'POS = {\n'
    " 'AES': '''module aes_component(input wire [127:0] state, input wire [127:0] round_key, output wire [127:0] result);\n"
    'assign result = state ^ round_key;\n'
    'endmodule\n'
    "''',\n"
    " 'SHA256': '''module sha256_component(input wire [31:0] x, output wire [31:0] result);\n"
    'assign result = {x[1:0],x[31:2]} ^ {x[12:0],x[31:13]} ^ {x[21:0],x[31:22]};\n'
    'endmodule\n'
    "''',\n"
    " 'XTEA': '''module xtea_component(input wire [31:0] x, input wire [31:0] k, input wire [31:0] s, output wire [31:0] result);\n"
    'assign result = (((x << 4) ^ (x >> 5)) + x) ^ (s + k);\n'
    'endmodule\n'
    "''',\n"
    " 'FEISTEL': '''module feistel_component(input wire [15:0] l, input wire [15:0] r, input wire [15:0] f, output wire [31:0] result);\n"
    'assign result = {r,l ^ f};\n'
    'endmodule\n'
    "''',\n"
    '}\n'
    'NEG = {\n'
    " 'counter': 'module counter(input wire clk, output reg [31:0] q);\\nalways @(posedge clk) q <= q + 1;\\nendmodule\\n',\n"
    " 'parity': 'module parity(input wire [127:0] x, output wire y);\\nassign y = ^x;\\nendmodule\\n',\n"
    " 'crc_step': 'module crc_step(input wire [31:0] x, output wire [31:0] y);\\nassign y = (x << 1) ^ (x[31] ? 32\\'h04c11db7 : 32\\'h0);\\nendmodule\\n',\n"
    " 'mixer': 'module mixer(input wire [31:0] a,b, output wire [31:0] y);\\nassign y = (a + b) ^ (a >> 5);\\nendmodule\\n',\n"
    " 'misleading_name': 'module aes_counter(input wire clk, output reg [31:0] q);\\nalways @(posedge clk) q <= q + 1;\\nendmodule\\n',\n"
    " 'comments_only': '// AES SHA256 XTEA FEISTEL\\n/* AES\\nSHA256 */\\nmodule plain(input wire x, output wire y);\\nassign y = x;\\nendmodule\\n',\n"
    '}\n'
    'PUBLIC = [\n'
    " ('AES','secworks/aes','src/rtl/aes_core.v'),\n"
    " ('SHA256','secworks/sha256','src/rtl/sha256_core.v'),\n"
    " ('XTEA','secworks/xtea','src/rtl/xtea_core.v'),\n"
    " ('FEISTEL','bonna79/jtcores','cores/cps2/hdl/jtcps2_fn1.v'),\n"
    ']\n'
    '\n'
    'def anonymize_label(code, family):\n'
    '    # Only for our four small fixtures; does not transform user RTL.\n'
    "    return re.sub(re.escape(family)+r'_component', 'neutral_component', code, flags=re.I)\n"
    '\n'
    'def run():\n'
    '    rows=[]\n'
    "    with tempfile.TemporaryDirectory(prefix='fpga_bench_') as d:\n"
    '        def test(name, expected, group, code):\n'
    "            p=pathlib.Path(d)/(name+'.v'); p.write_text(code,encoding='utf-8')\n"
    "            r=analyze(p); hits=r['algorithm_names']; detected=bool(hits)\n"
    "            rows.append(dict(case=name,group=group,expected_label=expected,detected_names=hits,signal=detected,sha256=r['sha256']))\n"
    '        for fam,code in POS.items():\n'
    "            test(fam+'_named',fam,'label_presente',code)\n"
    "            test(fam+'_neutral',fam,'label_assente',anonymize_label(code,fam))\n"
    "        for name,code in NEG.items(): test(name,None,'non_crittografico',code)\n"
    '    groups={}\n'
    "    for group in ('label_presente','label_assente','non_crittografico'):\n"
    "        selected=[x for x in rows if x['group']==group]\n"
    "        good=sum((x['expected_label'] in x['detected_names']) if x['expected_label'] else not x['signal'] for x in selected)\n"
    "        groups[group]={'correct':good,'total':len(selected)}\n"
    "    return {'timestamp':datetime.datetime.now().astimezone().isoformat(timespec='seconds'),'scope':'Test lessicale su componenti didattici; non validazione funzionale o su netlist sintetizzati.','groups':groups,'rows':rows}\n"
    '\n'
    'def public_run():\n'
    '    # Explicit optional download; only these public sources, never user RTL/keys.\n'
    '    rows=[]\n'
    "    with tempfile.TemporaryDirectory(prefix='fpga_public_') as d:\n"
    '        for fam,repo,path in PUBLIC:\n'
    "            url=f'https://raw.githubusercontent.com/{repo}/master/{path}'\n"
    "            row={'expected_family':fam,'url':url,'ref':'master (mobile)'}\n"
    '            try:\n'
    '                with urllib.request.urlopen(url,timeout=20) as res:\n'
    '                    data=res.read(2_000_001)\n'
    "                if len(data)>2_000_000: raise ValueError('File troppo grande')\n"
    "                p=pathlib.Path(d)/(fam+'.v'); p.write_bytes(data); r=analyze(p)\n"
    "                row.update(sha256=r['sha256'],detected_names=r['algorithm_names'],balanced=r['counts'].get('moduli',0)>0 and r['counts'].get('moduli',0)==r['counts'].get('endmodule',0))\n"
    "            except Exception as e: row['error']=str(e)\n"
    '            rows.append(row)\n'
    '    return rows\n'
    '\n'
    'def format_text(report):\n'
    "    lines=['FPGA Cryptographic Analyzer – Step 2',report['timestamp'],report['scope'],'','CASO | ATTESO | NOMI RILEVATI']\n"
    "    for x in report['rows']:\n"
    '        lines.append(f"{x[\'case\']} | {x[\'expected_label\'] or \'nessuno\'} | {x[\'detected_names\'] or \'nessuno\'}")\n'
    "    lines+=['','RISULTATI PER GRUPPO']\n"
    '    for name,g in report[\'groups\'].items(): lines.append(f"{name}: {g[\'correct\']}/{g[\'total\']} classificazioni testuali corrette")\n'
    "    lines+=['','Un nome non prova un algoritmo, e la sua assenza non lo esclude.','Il caso AES illustra solo AddRoundKey; SHA256, XTEA e Feistel sono componenti, non core completi.','Non estrapolare percentuali da questo piccolo corpus a netlist rbf2src.']\n"
    "    if 'public' in report:\n"
    "        lines+=['','SORGENTI PUBBLICI (download esplicito)']\n"
    '        for x in report[\'public\']: lines.append(f"{x[\'expected_family\']} | {x.get(\'detected_names\',x.get(\'error\'))} | {x[\'url\']} | SHA256={x.get(\'sha256\',\'n/d\')}")\n'
    "    return '\\n'.join(lines)+'\\n'\n"
    '\n'
    'def main(argv=None):\n'
    "    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--public',action='store_true',help='Scarica quattro sorgenti pubblici per il test aggiuntivo'); p.add_argument('--report'); p.add_argument('--json'); a=p.parse_args(argv)\n"
    '    r=run()\n'
    "    if a.public: r['public']=public_run()\n"
    "    s=format_text(r); print(s,end='')\n"
    '    if a.report:\n'
    "        with open(a.report,'x',encoding='utf-8') as f: f.write(s)\n"
    '    if a.json:\n'
    "        with open(a.json,'x',encoding='utf-8') as f: json.dump(r,f,ensure_ascii=False,indent=2)\n"
    "if __name__=='__main__': main()\n"
))

# ===== Motore originale: step3 =====
_embedded_module('step3', r'''#!/usr/bin/env python3
"""Public-HDL laboratory: generic synthesis statistics, not an algorithm identifier."""
import argparse, collections, csv, datetime, hashlib, json, os, pathlib, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent
SPECS = {
 'AES': ('https://github.com/secworks/aes.git','src/rtl','aes_core', ['aes_core.v','aes_decipher_block.v','aes_encipher_block.v','aes_inv_sbox.v','aes_key_mem.v','aes_sbox.v']),
 'SHA256': ('https://github.com/secworks/sha256.git','src/rtl','sha256_core',['sha256_core.v','sha256_k_constants.v','sha256_w_mem.v']),
 'XTEA': ('https://github.com/secworks/xtea.git','src/rtl','xtea_core',['xtea_core.v']),
 'FEISTEL_CPS2_FN1': ('https://github.com/bonna79/jtcores.git','cores/cps2/hdl','jtcps2_fn1',['jtcps2_fn1.v','jtcps2_fn_sbox.v','jtcps2_sbox.v']),
}
CONTROLS = ['counter32','crc32_step','mixer32','muxbank','lfsr32','parity128']
MODES = {'gates':'abc -g simple','lut4':'abc -lut 4'}

def run(cmd,cwd=None,timeout=600):
    p=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=timeout)
    if p.returncode: raise RuntimeError(f"Comando fallito ({p.returncode}): {cmd[0]}\n{p.stdout[-5000:]}")
    return p.stdout

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def stats(module):
    cells=module.get('cells',{})
    counts=collections.Counter(c['type'] for c in cells.values())
    n=sum(counts.values())
    def count(fn): return sum(v for k,v in counts.items() if fn(k.upper()))
    ff=count(lambda t:'DFF' in t or 'LATCH' in t)
    xor=count(lambda t:t in ('$_XOR_','$_XNOR_','$XOR','$XNOR'))
    lut=count(lambda t:t in ('$LUT','$_LUT_'))
    mux=count(lambda t:'MUX' in t)
    return {'cells':n,'ff_latch_cells':ff,'xor_xnor_cells':xor,'lut_cells':lut,'mux_cells':mux,
            'xor_fraction':round(xor/n,6) if n else 0,'cell_types':dict(sorted(counts.items()))}

def anonymize(module):
    # Change only JSON identifiers, not connectivity. Statistics must be invariant.
    return {'cells':{f'c{i}':{'type':v['type'],'connections':v.get('connections',{})} for i,v in enumerate(module.get('cells',{}).values())}}

def selftest():
    m={'cells':{'aes_fake':{'type':'$_XOR_'},'foo':{'type':'$_DFF_P_'},'bar':{'type':'$lut'},'baz':{'type':'$_MUX_'}}}
    s=stats(m)
    assert (s['cells'],s['ff_latch_cells'],s['xor_xnor_cells'],s['lut_cells'],s['mux_cells'])==(4,1,1,1,1)
    assert s==stats(anonymize(m))
    assert stats({'cells':{}})['cells']==0
    print('Autotest statistiche JSON: OK')

def source(case,cache):
    if case in CONTROLS:
        f=ROOT/'controls'/'controls.v'
        return case,[f],{'origin':'controllo didattico locale','sha256':{f.name:digest(f)}}
    url,sub,top,names=SPECS[case]
    repo=cache/case
    if not repo.exists():
        tmp=cache/(case+'.partial')
        if tmp.exists(): raise RuntimeError(f'Cartella download incompleto: {tmp}; rinominala o rimuovila e riprova')
        cmd=['git','clone','--depth','1','--branch','master']
        if case.startswith('FEISTEL'): cmd+=['--filter=blob:none','--sparse']
        run(cmd+[url,str(tmp)],timeout=900)
        if case.startswith('FEISTEL'): run(['git','sparse-checkout','set',sub],cwd=tmp,timeout=900)
        tmp.rename(repo)
    commit=run(['git','rev-parse','HEAD'],cwd=repo).strip()
    fs=[repo/sub/n for n in names]
    if not all(p.is_file() for p in fs): raise RuntimeError('Sorgenti mancanti: '+', '.join(str(p) for p in fs if not p.is_file()))
    return top,fs,{'origin':url,'commit':commit,'sha256':{p.name:digest(p) for p in fs}}

def synth(case,mode,top,files,work,yosys):
    work.mkdir(parents=True,exist_ok=True)
    # Copy to a private per-case directory: paths containing spaces are harmless.
    src=work/'src'; src.mkdir(exist_ok=True)
    for i,f in enumerate(files): shutil.copyfile(f,src/f.name)
    read='read_verilog '+' '.join('src/'+f.name for f in files)
    script=f'{read}\nhierarchy -check -top {top}\nsynth -top {top} -flatten -noabc\n{MODES[mode]}\nclean\ncheck -assert\nwrite_json netlist.json\n'
    (work/'run.ys').write_text(script)
    p=subprocess.run([yosys,'-Q','-T','-s','run.ys'],cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=900)
    (work/'yosys.log').write_text(p.stdout)
    if p.returncode: raise RuntimeError(f'Yosys exit={p.returncode}; vedi {work}/yosys.log\n{p.stdout[-2000:]}')
    net=json.loads((work/'netlist.json').read_text())
    module=net['modules'][top]
    s=stats(module)
    return {**s,'invarianza_nomi_json':s==stats(anonymize(module)),'log':str(work/'yosys.log')}

def export(out,report):
    (out/'benchmark_step3.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    fields=['case','group','mode','status','cells','ff_latch_cells','xor_xnor_cells','lut_cells','mux_cells','xor_fraction','invarianza_nomi_json','error']
    with (out/'benchmark_step3.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(report['rows'])
    lines=['FPGA Analyzer – Step 3','Data: '+report['timestamp'],'Yosys: '+report['yosys'],report['scope'],'', 'CAMPIONE | MODO | STATO | CELLE | FF/LATCH | XOR/XNOR | LUT | MUX | INVARIANZA NOMI']
    for r in report['rows']:
        lines.append(' | '.join(str(r.get(k,'-')) for k in ['case','mode','status','cells','ff_latch_cells','xor_xnor_cells','lut_cells','mux_cells','invarianza_nomi_json']))
        if r.get('error'):lines.append('  ERRORE: '+r['error'])
    lines+=['','RISULTATI EURISTICA DIDATTICA (XOR espliciti >=10% delle celle, non classificatore crittografico)']
    for mode,c in report.get('heuristic',{}).items(): lines.append(mode+': '+json.dumps(c,ensure_ascii=False))
    lines+=['','I nomi JSON sono neutralizzati in memoria per il test di invarianza, non si tratta di equivalenza funzionale.', 'Le LUT possono assorbire XOR; il conteggio XOR esplicito non misura le operazioni matematiche originali.', 'FN1 è una sola rete CPS2, non la decifratura CPS2 completa. I risultati non sono applicabili automaticamente a Quartus/Cyclone V o a rbf2src.', 'Non sono state analizzate licenze, chiavi o core proprietari. Nessuna identificazione di algoritmo sconosciuto.']
    (out/'benchmark_step3.txt').write_text('\n'.join(lines)+'\n')

def heuristic(rows):
    result={}
    for mode in MODES:
        c={'TP':0,'FN':0,'FP':0,'TN':0,'errori_esclusi':0}
        for r in rows:
            if r['mode']!=mode:continue
            if r['status']!='OK': c['errori_esclusi']+=1;continue
            positive=r['group']=='crypto_reference'; flag=r['xor_fraction']>=0.1
            c['TP' if flag and positive else 'FP' if flag else 'FN' if positive else 'TN']+=1
        result[mode]=c
    return result

def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--selftest',action='store_true');p.add_argument('--controls-only',action='store_true');p.add_argument('--output-dir',type=pathlib.Path,default=pathlib.Path.home()/'Documents'/'FPGA_Analyzer_Integrato'/'Step3');args=p.parse_args(argv)
    selftest()
    if args.selftest:return 0
    yosys=shutil.which('yosys'); git=shutil.which('git')
    if not yosys: print('ERRORE: yosys non trovato nel PATH');return 2
    if not git and not args.controls_only:print('ERRORE: git non trovato');return 2
    stamp=datetime.datetime.now().astimezone();out=args.output_dir.expanduser().resolve()/stamp.strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    cache=args.output_dir.expanduser().resolve()/'sorgenti_pubblici';cache.mkdir(parents=True,exist_ok=True)
    report={'timestamp':stamp.isoformat(),'yosys':run([yosys,'-V']).strip(),'scope':'Benchmark di sintesi su riferimenti pubblici e controlli locali. Non validazione funzionale.','rows':[],'sources':{}}
    cases=([] if args.controls_only else list(SPECS))+CONTROLS
    try:
        for case in cases:
            print(f'[{datetime.datetime.now():%H:%M:%S}] {case}',flush=True)
            group='control' if case in CONTROLS else 'crypto_reference'
            try:top,files,meta=source(case,cache);report['sources'][case]=meta;err=None
            except Exception as e:err=str(e)
            for mode in MODES:
                r={'case':case,'group':group,'mode':mode}
                try:
                    if err:raise RuntimeError(err)
                    r.update(synth(case,mode,top,files,out/'work'/case/mode,yosys));r['status']='OK'
                    print(f"  {mode}: {r['cells']} celle",flush=True)
                except Exception as e:r.update(status='ERRORE',error=str(e));print(f'  {mode}: ERRORE',flush=True)
                report['rows'].append(r)
            report['heuristic']=heuristic(report['rows']);export(out,report)
    finally:
        report['heuristic']=heuristic(report['rows']);export(out,report)
        print('\nReport salvati in:',out,flush=True)
    return int(any(r['status']!='OK' for r in report['rows']))
if __name__=='__main__':sys.exit(main())
''')

# ===== Motore originale: step4 =====
_embedded_module('step4', r'''#!/usr/bin/env python3
"""Step 4: descriptive Boolean statistics on the public Step 3 laboratory."""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
CASES = {
    'AES': 'aes_core', 'SHA256': 'sha256_core', 'XTEA': 'xtea_core',
    'FEISTEL_CPS2_FN1': 'jtcps2_fn1', **{x:x for x in (
        'counter32','crc32_step','mixer32','muxbank','lfsr32','parity128')}
}
MODES = ('gates','lut4')

def integer(s):
    if isinstance(s,int) and s >= 0: return s
    if isinstance(s,str) and s and set(s)<=set('01'): return int(s,2)
    raise ValueError(f'Parametro binario non valido: {s!r}')

@lru_cache(maxsize=131072)
def boolean(width, mask):
    if not 0 <= width <= 4 or not 0 <= mask < (1 << (1 << width)):
        raise ValueError('Tabella o larghezza fuori dal dominio LUT4')
    # Yosys $lut: bit i = LUT[i], A[0] is the least significant address bit.
    raw = [(mask >> i)&1 for i in range(1<<width)]
    support = [j for j in range(width) if any(raw[i]!=raw[i^(1<<j)] for i in range(len(raw)))]
    n = len(support)
    # Remove mathematically inessential inputs (not physical tied pins).
    v = [raw[sum(((i>>k)&1)<<j for k,j in enumerate(support))] for i in range(1<<n)]
    anf = v[:]
    for j in range(n):
        for i in range(len(v)):
            if i & (1<<j): anf[i] ^= anf[i^(1<<j)]
    degree = max((bin(i).count('1') for i,c in enumerate(anf) if c),default=0)
    walsh = [1-2*x for x in v]
    for j in range(n):
        step=1<<j
        for k in range(0,len(v),2*step):
            for i in range(k,k+step):
                a,b=walsh[i],walsh[i+step]; walsh[i],walsh[i+step]=a+b,a-b
    peak=max(map(abs,walsh)); weight=sum(v)
    nl=(len(v)-peak)//2
    return {'width':width,'support':n,'degree':degree,'balanced':2*weight==len(v),
            'constant':n==0,'affine':degree<=1,'parity_multi':n>=2 and degree==1,
            'weight':weight,'walsh_peak':peak,'nonlinearity':nl,
            'normalized_nl':nl/len(v)}

def selftest():
    for w in range(1,5):
        # Exhaustive truth tables through 3 inputs; all 4-input tables are optional.
        masks=range(1<<(1<<w)) if w<=3 else (0,65535,0x6996,0x8000,0xaaaa,0xcccc,0xf0f0,0xff00)
        for m in masks:
            a=boolean(w,m)
            b=boolean(w,m^((1<<(1<<w))-1))
            assert all(a[k]==b[k] for k in ('support','degree','balanced','nonlinearity','walsh_peak'))
    a=boolean(2,0b0110); assert (a['degree'],a['support'],a['balanced'],a['nonlinearity'],a['parity_multi'])==(1,2,True,0,True)
    a=boolean(2,0b1000); assert (a['degree'],a['support'],a['balanced'],a['nonlinearity'])==(2,2,False,1)
    a=boolean(4,0xaaaa); assert (a['degree'],a['support'])==(1,1)
    assert boolean(4,0)['constant'] and boolean(4,65535)['constant']
    a=boolean(3,0xe8); assert a['degree']==2 and a['balanced'] and a['nonlinearity']==2
    a=boolean(4,0x6996); assert a['degree']==1 and a['support']==4 and a['balanced']
    # Cross-check transform with direct Walsh computation, every 3-input function.
    for m in range(256):
        n=3; vals=[(m>>i)&1 for i in range(8)]
        peak=max(abs(sum((-1)**(vals[i] ^ (bin(i&u).count('1')%2)) for i in range(8))) for u in range(8))
        assert boolean(n,m)['normalized_nl']==(8-peak)/16
    print('Autotest matematico LUT: OK (costanti, XOR, AND, maggioranza, Walsh diretto)',flush=True)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def analyze(module,mode):
    types=collections.Counter(); degrees=collections.Counter(); supports=collections.Counter(); widths=collections.Counter(); nl_hist=collections.Counter(); joint=collections.Counter()
    counts=collections.Counter(); errors=collections.Counter(); total_nl=0.0
    for c in module.get('cells',{}).values():
        typ=c['type']; types[typ]+=1
        if typ=='$scopeinfo': continue
        counts['logic_cells']+=1
        if 'DFF' in typ.upper() or 'LATCH' in typ.upper(): counts['ff_latch']+=1
        if typ in ('$_XOR_','$_XNOR_','$xor','$xnor'): counts['explicit_xor']+=1
        if typ!='$lut': continue
        counts['lut_total']+=1
        try:
            p=c['parameters']; w=integer(p['WIDTH']); m=integer(p['LUT'])
            if len(c['connections']['A'])!=w or len(c['connections']['Y'])!=1: raise ValueError('porte LUT incoerenti')
            a=boolean(w,m)
        except (KeyError,TypeError,ValueError) as e:
            counts['lut_invalid']+=1; errors[str(e)]+=1; continue
        counts['lut_valid']+=1
        widths[str(w)]+=1; supports[str(a['support'])]+=1; degrees[str(a['degree'])]+=1
        nl_hist[str(a['normalized_nl'])]+=1; joint[f"{a['support']}:{a['degree']}"]+=1
        for key in ('balanced','constant','affine','parity_multi'):
            counts[key]+=int(a[key])
        counts['nonlinear']+=int(a['degree']>=2)
        total_nl+=a['normalized_nl']
    result={k:counts[k] for k in ('logic_cells','ff_latch','explicit_xor','lut_total','lut_valid','lut_invalid')}
    result['all_cells']=sum(types.values()); result['metadata_cells']=types['$scopeinfo']; result['cell_types']=dict(sorted(types.items()))
    n=counts['lut_valid']
    for k in ('balanced','constant','affine','parity_multi','nonlinear'):
        result[k]=counts[k] if n else None; result[k+'_fraction']=counts[k]/n if n else None
    result['mean_normalized_nl']=total_nl/n if n else None
    result.update(width_hist=dict(widths),support_hist=dict(supports),degree_hist=dict(degrees),normalized_nl_hist=dict(nl_hist),support_degree_hist=dict(joint),lut_errors=dict(errors))
    return result

def choose_run(path):
    path=path.expanduser().resolve()
    if (path/'benchmark_step3.json').is_file(): return path
    if (path/'risultati').is_dir(): path=path/'risultati'
    if path.is_dir():
        found=sorted((p for p in path.iterdir() if p.is_dir() and (p/'benchmark_step3.json').is_file()),key=lambda p:p.name)
        if found: return found[-1]
    raise RuntimeError(f'Nessun risultato Step 3 trovato in {path}. Specifica la cartella della singola esecuzione.')

FIELDS=['case','group','mode','status','all_cells','logic_cells','metadata_cells','ff_latch','explicit_xor','lut_total','lut_valid','lut_invalid','constant','affine','nonlinear','balanced','parity_multi','nonlinear_fraction','balanced_fraction','parity_multi_fraction','mean_normalized_nl','degree_hist','support_hist','error']

def export(out,report):
    (out/'benchmark_step4.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    with (out/'benchmark_step4.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction='ignore');w.writeheader();w.writerows(report['rows'])
    lines=['FPGA Analyzer – Step 4','Data: '+report['timestamp'],'Origine: '+report['step3_run'],'Yosys Step 3: '+report['yosys'],report['scope'],'','CAMPIONE | MODO | STATO | LUT VALIDE/TOTALI | NONLINEARI % | BILANCIATE % | PARITA MULTI % | NL MEDIA NORMALIZZATA | GRADO']
    def pct(x): return '-' if x is None else f'{100*x:.2f}'
    for r in report['rows']:
        lines.append(' | '.join([r['case'],r['mode'],r['status'],f"{r.get('lut_valid','-')}/{r.get('lut_total','-')}",pct(r.get('nonlinear_fraction')),pct(r.get('balanced_fraction')),pct(r.get('parity_multi_fraction')),pct(r.get('mean_normalized_nl')),str(r.get('degree_hist','-'))]))
        if r.get('error'):lines.append('  '+r['error'])
    lines+=['','Riepilogo: '+json.dumps(report.get('summary',{}),ensure_ascii=False),'','NOTE: denominatore = LUT decodificate, non tutte le celle. Le metriche LUT non sono applicabili alle porte gates.', 'NL = distanza minima da una funzione affine, normalizzata per 2^supporto. Il grado zero include la funzione nulla per convenzione.', 'Il supporto misura ingressi formalmente essenziali della tabella, senza propagare costanti o alias della rete.', 'Nonlinearita locale e bilanciamento non dimostrano crittografia. Nessun classificatore o soglia addestrata sui dieci campioni.', 'Verifica dei conteggi Step 3, non equivalenza funzionale. Solo riferimenti pubblici e controlli locali; nessuna analisi di licenze o netlist proprietari.', 'Yosys LUT4 non rappresenta esattamente ALM Quartus/Cyclone V.']
    (out/'benchmark_step4.txt').write_text('\n'.join(lines)+'\n')

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step3',nargs='?',type=Path,default=Path.home()/'Documents'/'FPGA_Analyzer_Integrato'/'Step3');p.add_argument('--selftest',action='store_true');p.add_argument('--output-dir',type=Path,default=Path.home()/'Documents'/'FPGA_Analyzer_Integrato'/'Step4');args=p.parse_args(argv)
    selftest()
    if args.selftest:return 0
    try: run=choose_run(args.step3); old=json.loads((run/'benchmark_step3.json').read_text())
    except (OSError,ValueError,RuntimeError) as e: print('ERRORE:',e,file=sys.stderr);return 2
    now=dt.datetime.now().astimezone();out=args.output_dir.expanduser().resolve()/now.strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    report={'timestamp':now.isoformat(),'step3_run':str(run),'step3_report_sha256':digest(run/'benchmark_step3.json'),'yosys':old.get('yosys','sconosciuto'),'scope':'Statistiche matematiche descrittive sulle LUT dei dieci campioni pubblici/didattici Step 3. Nessuna identificazione algoritmica.','rows':[]}
    print('Risultati Step 3:',run,flush=True)
    indexed={(r.get('case'),r.get('mode')):r for r in old.get('rows',[])}
    for case,top in CASES.items():
        for mode in MODES:
            r={'case':case,'group':'control' if top==case else 'crypto_reference','mode':mode}
            try:
                before=indexed.get((case,mode),{})
                if before.get('status')!='OK':raise ValueError('Sintesi Step 3 mancante o non riuscita')
                path=run/'work'/case/mode/'netlist.json'
                data=json.loads(path.read_text()); module=data['modules'][top]
                r.update(analyze(module,mode));r['netlist_sha256']=digest(path)
                match=(r['all_cells']==before['cells'] and r['lut_total']==before['lut_cells'] and r['ff_latch']==before['ff_latch_cells'] and r['explicit_xor']==before['xor_xnor_cells'])
                r['step3_counts_match']=match
                if not match:raise ValueError('Conteggi incompatibili con il report Step 3')
                if mode=='lut4' and (not r['lut_valid'] or r['lut_invalid']):raise ValueError('LUT mancanti o non decodificabili; metriche parziali')
                r['status']='OK'
            except (OSError,ValueError,KeyError,TypeError) as e:r.update(status='ERRORE',error=str(e))
            report['rows'].append(r)
            print(f"[{dt.datetime.now():%H:%M:%S}] {case:18} {mode:5} {r['status']} LUT valide: {r.get('lut_valid','-')}",flush=True)
    report['summary']={'expected':20,'ok':sum(r['status']=='OK' for r in report['rows']),'errors':sum(r['status']!='OK' for r in report['rows'])}
    export(out,report);print('\nReport salvati in:',out,flush=True)
    return int(report['summary']['errors']>0)
if __name__=='__main__':sys.exit(main())
''')

# ===== Motore originale: lut_math =====
_embedded_module('lut_math', r'''#!/usr/bin/env python3
"""Step 4: descriptive Boolean statistics on the public Step 3 laboratory."""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
CASES = {
    'AES': 'aes_core', 'SHA256': 'sha256_core', 'XTEA': 'xtea_core',
    'FEISTEL_CPS2_FN1': 'jtcps2_fn1', **{x:x for x in (
        'counter32','crc32_step','mixer32','muxbank','lfsr32','parity128')}
}
MODES = ('gates','lut4')

def integer(s):
    if isinstance(s,int) and s >= 0: return s
    if isinstance(s,str) and s and set(s)<=set('01'): return int(s,2)
    raise ValueError(f'Parametro binario non valido: {s!r}')

@lru_cache(maxsize=131072)
def boolean(width, mask):
    if not 0 <= width <= 6 or not 0 <= mask < (1 << (1 << width)):
        raise ValueError('Tabella o larghezza fuori dal dominio LUT6')
    # Yosys $lut: bit i = LUT[i], A[0] is the least significant address bit.
    raw = [(mask >> i)&1 for i in range(1<<width)]
    support = [j for j in range(width) if any(raw[i]!=raw[i^(1<<j)] for i in range(len(raw)))]
    n = len(support)
    # Remove mathematically inessential inputs (not physical tied pins).
    v = [raw[sum(((i>>k)&1)<<j for k,j in enumerate(support))] for i in range(1<<n)]
    anf = v[:]
    for j in range(n):
        for i in range(len(v)):
            if i & (1<<j): anf[i] ^= anf[i^(1<<j)]
    degree = max((bin(i).count('1') for i,c in enumerate(anf) if c),default=0)
    walsh = [1-2*x for x in v]
    for j in range(n):
        step=1<<j
        for k in range(0,len(v),2*step):
            for i in range(k,k+step):
                a,b=walsh[i],walsh[i+step]; walsh[i],walsh[i+step]=a+b,a-b
    peak=max(map(abs,walsh)); weight=sum(v)
    nl=(len(v)-peak)//2
    return {'width':width,'support':n,'degree':degree,'balanced':2*weight==len(v),
            'constant':n==0,'affine':degree<=1,'parity_multi':n>=2 and degree==1,
            'weight':weight,'walsh_peak':peak,'nonlinearity':nl,
            'normalized_nl':nl/len(v)}

def selftest():
    for w in range(1,5):
        # Exhaustive truth tables through 3 inputs; all 4-input tables are optional.
        masks=range(1<<(1<<w)) if w<=3 else (0,65535,0x6996,0x8000,0xaaaa,0xcccc,0xf0f0,0xff00)
        for m in masks:
            a=boolean(w,m)
            b=boolean(w,m^((1<<(1<<w))-1))
            assert all(a[k]==b[k] for k in ('support','degree','balanced','nonlinearity','walsh_peak'))
    a=boolean(2,0b0110); assert (a['degree'],a['support'],a['balanced'],a['nonlinearity'],a['parity_multi'])==(1,2,True,0,True)
    a=boolean(2,0b1000); assert (a['degree'],a['support'],a['balanced'],a['nonlinearity'])==(2,2,False,1)
    a=boolean(4,0xaaaa); assert (a['degree'],a['support'])==(1,1)
    assert boolean(4,0)['constant'] and boolean(4,65535)['constant']
    a=boolean(3,0xe8); assert a['degree']==2 and a['balanced'] and a['nonlinearity']==2
    a=boolean(4,0x6996); assert a['degree']==1 and a['support']==4 and a['balanced']
    # Cross-check transform with direct Walsh computation, every 3-input function.
    for m in range(256):
        n=3; vals=[(m>>i)&1 for i in range(8)]
        peak=max(abs(sum((-1)**(vals[i] ^ (bin(i&u).count('1')%2)) for i in range(8))) for u in range(8))
        assert boolean(n,m)['normalized_nl']==(8-peak)/16
    print('Autotest matematico LUT: OK (costanti, XOR, AND, maggioranza, Walsh diretto)',flush=True)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def analyze(module,mode):
    types=collections.Counter(); degrees=collections.Counter(); supports=collections.Counter(); widths=collections.Counter(); nl_hist=collections.Counter(); joint=collections.Counter()
    counts=collections.Counter(); errors=collections.Counter(); total_nl=0.0
    for c in module.get('cells',{}).values():
        typ=c['type']; types[typ]+=1
        if typ=='$scopeinfo': continue
        counts['logic_cells']+=1
        if 'DFF' in typ.upper() or 'LATCH' in typ.upper(): counts['ff_latch']+=1
        if typ in ('$_XOR_','$_XNOR_','$xor','$xnor'): counts['explicit_xor']+=1
        if typ!='$lut': continue
        counts['lut_total']+=1
        try:
            p=c['parameters']; w=integer(p['WIDTH']); m=integer(p['LUT'])
            if len(c['connections']['A'])!=w or len(c['connections']['Y'])!=1: raise ValueError('porte LUT incoerenti')
            a=boolean(w,m)
        except (KeyError,TypeError,ValueError) as e:
            counts['lut_invalid']+=1; errors[str(e)]+=1; continue
        counts['lut_valid']+=1
        widths[str(w)]+=1; supports[str(a['support'])]+=1; degrees[str(a['degree'])]+=1
        nl_hist[str(a['normalized_nl'])]+=1; joint[f"{a['support']}:{a['degree']}"]+=1
        for key in ('balanced','constant','affine','parity_multi'):
            counts[key]+=int(a[key])
        counts['nonlinear']+=int(a['degree']>=2)
        total_nl+=a['normalized_nl']
    result={k:counts[k] for k in ('logic_cells','ff_latch','explicit_xor','lut_total','lut_valid','lut_invalid')}
    result['all_cells']=sum(types.values()); result['metadata_cells']=types['$scopeinfo']; result['cell_types']=dict(sorted(types.items()))
    n=counts['lut_valid']
    for k in ('balanced','constant','affine','parity_multi','nonlinear'):
        result[k]=counts[k] if n else None; result[k+'_fraction']=counts[k]/n if n else None
    result['mean_normalized_nl']=total_nl/n if n else None
    result.update(width_hist=dict(widths),support_hist=dict(supports),degree_hist=dict(degrees),normalized_nl_hist=dict(nl_hist),support_degree_hist=dict(joint),lut_errors=dict(errors))
    return result

def choose_run(path):
    path=path.expanduser().resolve()
    if (path/'benchmark_step3.json').is_file(): return path
    if (path/'risultati').is_dir(): path=path/'risultati'
    if path.is_dir():
        found=sorted((p for p in path.iterdir() if p.is_dir() and (p/'benchmark_step3.json').is_file()),key=lambda p:p.name)
        if found: return found[-1]
    raise RuntimeError(f'Nessun risultato Step 3 trovato in {path}. Specifica la cartella della singola esecuzione.')

FIELDS=['case','group','mode','status','all_cells','logic_cells','metadata_cells','ff_latch','explicit_xor','lut_total','lut_valid','lut_invalid','constant','affine','nonlinear','balanced','parity_multi','nonlinear_fraction','balanced_fraction','parity_multi_fraction','mean_normalized_nl','degree_hist','support_hist','error']

def export(out,report):
    (out/'benchmark_step4.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    with (out/'benchmark_step4.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction='ignore');w.writeheader();w.writerows(report['rows'])
    lines=['FPGA Analyzer – Step 4','Data: '+report['timestamp'],'Origine: '+report['step3_run'],'Yosys Step 3: '+report['yosys'],report['scope'],'','CAMPIONE | MODO | STATO | LUT VALIDE/TOTALI | NONLINEARI % | BILANCIATE % | PARITA MULTI % | NL MEDIA NORMALIZZATA | GRADO']
    def pct(x): return '-' if x is None else f'{100*x:.2f}'
    for r in report['rows']:
        lines.append(' | '.join([r['case'],r['mode'],r['status'],f"{r.get('lut_valid','-')}/{r.get('lut_total','-')}",pct(r.get('nonlinear_fraction')),pct(r.get('balanced_fraction')),pct(r.get('parity_multi_fraction')),pct(r.get('mean_normalized_nl')),str(r.get('degree_hist','-'))]))
        if r.get('error'):lines.append('  '+r['error'])
    lines+=['','Riepilogo: '+json.dumps(report.get('summary',{}),ensure_ascii=False),'','NOTE: denominatore = LUT decodificate, non tutte le celle. Le metriche LUT non sono applicabili alle porte gates.', 'NL = distanza minima da una funzione affine, normalizzata per 2^supporto. Il grado zero include la funzione nulla per convenzione.', 'Il supporto misura ingressi formalmente essenziali della tabella, senza propagare costanti o alias della rete.', 'Nonlinearita locale e bilanciamento non dimostrano crittografia. Nessun classificatore o soglia addestrata sui dieci campioni.', 'Verifica dei conteggi Step 3, non equivalenza funzionale. Solo riferimenti pubblici e controlli locali; nessuna analisi di licenze o netlist proprietari.', 'Yosys LUT4 non rappresenta esattamente ALM Quartus/Cyclone V.']
    (out/'benchmark_step4.txt').write_text('\n'.join(lines)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step3',nargs='?',type=Path,default=ROOT.parent/'FPGA_Analyzer_Step3');p.add_argument('--selftest',action='store_true');args=p.parse_args()
    selftest()
    if args.selftest:return 0
    try: run=choose_run(args.step3); old=json.loads((run/'benchmark_step3.json').read_text())
    except (OSError,ValueError,RuntimeError) as e: print('ERRORE:',e,file=sys.stderr);return 2
    now=dt.datetime.now().astimezone();out=ROOT/'risultati'/now.strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    report={'timestamp':now.isoformat(),'step3_run':str(run),'step3_report_sha256':digest(run/'benchmark_step3.json'),'yosys':old.get('yosys','sconosciuto'),'scope':'Statistiche matematiche descrittive sulle LUT dei dieci campioni pubblici/didattici Step 3. Nessuna identificazione algoritmica.','rows':[]}
    print('Risultati Step 3:',run,flush=True)
    indexed={(r.get('case'),r.get('mode')):r for r in old.get('rows',[])}
    for case,top in CASES.items():
        for mode in MODES:
            r={'case':case,'group':'control' if top==case else 'crypto_reference','mode':mode}
            try:
                before=indexed.get((case,mode),{})
                if before.get('status')!='OK':raise ValueError('Sintesi Step 3 mancante o non riuscita')
                path=run/'work'/case/mode/'netlist.json'
                data=json.loads(path.read_text()); module=data['modules'][top]
                r.update(analyze(module,mode));r['netlist_sha256']=digest(path)
                match=(r['all_cells']==before['cells'] and r['lut_total']==before['lut_cells'] and r['ff_latch']==before['ff_latch_cells'] and r['explicit_xor']==before['xor_xnor_cells'])
                r['step3_counts_match']=match
                if not match:raise ValueError('Conteggi incompatibili con il report Step 3')
                if mode=='lut4' and (not r['lut_valid'] or r['lut_invalid']):raise ValueError('LUT mancanti o non decodificabili; metriche parziali')
                r['status']='OK'
            except (OSError,ValueError,KeyError,TypeError) as e:r.update(status='ERRORE',error=str(e))
            report['rows'].append(r)
            print(f"[{dt.datetime.now():%H:%M:%S}] {case:18} {mode:5} {r['status']} LUT valide: {r.get('lut_valid','-')}",flush=True)
    report['summary']={'expected':20,'ok':sum(r['status']=='OK' for r in report['rows']),'errors':sum(r['status']!='OK' for r in report['rows'])}
    export(out,report);print('\nReport salvati in:',out,flush=True)
    return int(report['summary']['errors']>0)
if __name__=='__main__':sys.exit(main())
''')

# ===== Motore originale: step5 =====
_embedded_module('step5', r'''#!/usr/bin/env python3
"""Public-HDL benchmark only. No proprietary netlists or license inputs."""
import argparse, csv, datetime as dt, json, math, random, shutil, subprocess, sys
from pathlib import Path
from statistics import mean
from lut_math import analyze, boolean, digest, choose_run, selftest as math_selftest
ROOT=Path(__file__).resolve().parent
BASE={
 'AES':('aes_core',['aes_core.v','aes_decipher_block.v','aes_encipher_block.v','aes_inv_sbox.v','aes_key_mem.v','aes_sbox.v'],'crypto'),
 'SHA256':('sha256_core',['sha256_core.v','sha256_k_constants.v','sha256_w_mem.v'],'crypto'),
 'XTEA':('xtea_core',['xtea_core.v'],'crypto'),
 'FEISTEL_CPS2_FN1':('jtcps2_fn1',['jtcps2_fn1.v','jtcps2_fn_sbox.v','jtcps2_sbox.v'],'crypto'),
 **{c:(c,['controls.v'],'control') for c in ('counter32','crc32_step','mixer32','muxbank','lfsr32','parity128')}
}
EXTRA={'xtea_reference':('xtea_reference',['xtea_reference.v'],'crypto'), **{c:(c,['controls_extra.v'],'control') for c in ('alu32','multiply16','mem_controller','fifo8x16')}}
WIDTHS=(3,4,5,6)
FEATURES=('nonlinear_fraction','balanced_fraction','parity_multi_fraction','mean_normalized_nl','ff_fraction')

def get_profile(row):
    return [row[k] for k in FEATURES]

def distance(a,b):
    return mean(abs(x-y) for x,y in zip(get_profile(a),get_profile(b)))

def nearest(row,refs):
    pos=[distance(row,r) for r in refs if r['group']=='crypto'];neg=[distance(row,r) for r in refs if r['group']=='control']
    if not pos or not neg:return None
    p,n=min(pos),min(neg)
    label='indeterminato' if math.isclose(p,n,abs_tol=1e-12) else ('crypto' if p<n else 'control')
    return {'d_crypto':p,'d_control':n,'prediction':label,'correct':label==row['group']}

def evaluate(rows):
    ok=[r for r in rows if r['status']=='OK'];results=[];stability=[];loo=[]
    for w in WIDTHS:
        refs=[r for r in ok if r['width']==w and r['split']=='reference']
        hold=[r for r in ok if r['width']==w and r['split']=='holdout']
        # Never fit thresholds or use a holdout as a reference.
        for r in hold:
            v=nearest(r,refs)
            if v is not None:results.append({'case':r['case'],'width':w,'expected':r['group'],**v})
        for r in refs:
            v=nearest(r,[q for q in refs if q['case']!=r['case']])
            if v is not None:loo.append({'case':r['case'],'width':w,'expected':r['group'],**v})
    for c in BASE.keys()|EXTRA.keys():
        rs={r['width']:r for r in ok if r['case']==c}
        if 4 not in rs:continue
        for w,r in sorted(rs.items()):
            if w==4:continue
            stability.append({'case':c,'width':w,'vs_width':4,'distance':distance(r,rs[4]),'feature_delta':{k:r[k]-rs[4][k] for k in FEATURES}})
    def counts(seq):
        out={}
        for w in WIDTHS:
            c={k:0 for k in ('TP','TN','FP','FN','indeterminati','valutati')}
            for r in seq:
                if r['width']!=w:continue
                c['valutati']+=1;p=r['prediction'];e=r['expected']
                k='indeterminati' if p=='indeterminato' else ('TP' if e=='crypto' and p=='crypto' else 'FN' if e=='crypto' else 'FP' if p=='crypto' else 'TN');c[k]+=1
            out[str(w)]=c
        return out
    return {'holdout':results,'holdout_counts':counts(results),'reference_leave_one_out':loo,'reference_loo_counts':counts(loo),'cross_width_drift':sorted(stability,key=lambda r:(r['case'],r['width']))}

def selftest():
    math_selftest();rng=random.Random(501)
    for w in (5,6):
        N=1<<w;full=(1<<N)-1
        for m in [0,full,1]+[rng.getrandbits(N) for _ in range(48)]:
            a=boolean(w,m);b=boolean(w,m^full)
            vals=[(m>>i)&1 for i in range(N)]
            peak=max(abs(sum(1-2*(vals[i]^ (bin(i&u).count('1')%2)) for i in range(N))) for u in range(N))
            assert a['normalized_nl']==(N-peak)/(2*N)
            assert a['degree']==b['degree'] or a['constant']
        m=sum((bin(i).count('1')%2)<<i for i in range(N));a=boolean(w,m)
        assert a['support']==w and a['degree']==1 and a['parity_multi'] and a['normalized_nl']==0
    def row(c,g,s,v):return {'case':c,'group':g,'split':s,'status':'OK','width':4,**dict.fromkeys(FEATURES,v)}
    rows=[row('a','crypto','reference',.9),row('b','control','reference',.1),row('c','crypto','holdout',.8),row('d','control','holdout',.2)]
    e=evaluate(rows);assert e['holdout_counts']['4']['TP']==1 and e['holdout_counts']['4']['TN']==1
    assert nearest(row('x','crypto','holdout',.5),rows[:2])['prediction']=='indeterminato'
    print('Autotest LUT5/6, Walsh diretto e valutazione: OK',flush=True)

def sources(case,run,old):
    top,names,group=(BASE|EXTRA)[case]
    if case in EXTRA:
        fs=[ROOT/n for n in names];meta={'origin':'HDL didattico locale, non validato funzionalmente','sha256':{f.name:digest(f) for f in fs}}
    else:
        fs=[run/'work'/case/'gates'/'src'/n for n in names]
        meta=old['sources'][case]
        for f in fs:
            if digest(f)!=meta['sha256'][f.name]:raise ValueError('Hash sorgente Step 3 diverso: '+str(f))
    return top,fs,group,meta

def synth(top,fs,w,work,yosys):
    work.mkdir(parents=True,exist_ok=True);src=work/'src';src.mkdir()
    for f in fs:shutil.copyfile(f,src/f.name)
    script='read_verilog '+' '.join('src/'+f.name for f in fs)+f'\nhierarchy -check -top {top}\nsynth -top {top} -flatten -noabc\nabc -lut {w}\nclean\ncheck -assert\nwrite_json netlist.json\n'
    (work/'run.ys').write_text(script)
    with (work/'yosys.log').open('w') as log:
        p=subprocess.run([yosys,'-Q','-T','-s','run.ys'],cwd=work,stdout=log,stderr=subprocess.STDOUT,timeout=900)
    if p.returncode:raise RuntimeError('Yosys exit '+str(p.returncode)+'; log: '+str(work/'yosys.log'))
    path=work/'netlist.json';m=json.loads(path.read_text())['modules'][top];a=analyze(m,'lut'+str(w))
    a['netlist_sha256']=digest(path)
    if a['lut_invalid'] or not a['lut_valid']:raise ValueError('LUT mancanti/non decodificate')
    if any(int(k)>w for k in a['width_hist']):raise ValueError('LUT oltre larghezza prevista')
    a['ff_fraction']=a['ff_latch']/a['logic_cells'];return a

def export(out,report):
    rows=report['rows'];e=evaluate(rows);report['evaluation']=e
    report['summary']={'expected':len(BASE|EXTRA)*len(WIDTHS),'ok':sum(r['status']=='OK' for r in rows),'errors':sum(r['status']!='OK' for r in rows),'processed':len(rows)}
    (out/'benchmark_step5.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    fields=['case','group','split','width','status','logic_cells','ff_latch','lut_total','lut_valid','lut_invalid',*FEATURES,'degree_hist','support_hist','step3_lut4_count_match','error']
    with (out/'benchmark_step5.csv').open('w',newline='',encoding='utf-8') as f:
        c=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');c.writeheader();c.writerows(rows)
    with (out/'valutazione_step5.csv').open('w',newline='',encoding='utf-8') as f:
        c=csv.DictWriter(f,fieldnames=['case','width','expected','d_crypto','d_control','prediction','correct']);c.writeheader();c.writerows(e['holdout'])
    lines=['FPGA Analyzer – Step 5',report['timestamp'],'Yosys: '+report['yosys'],'Sorgenti verificati Step 3: '+report['step3_run'],report['scope'],'','CASO | SPLIT | LUT MAX | STATO | LUT VALIDE | NON LINEARI % | BILANCIATE % | NL MEDIA % | FF %']
    def pct(r,k):return f'{100*r[k]:.2f}' if r.get(k) is not None else '-'
    for r in rows:
        lines.append(' | '.join(map(str,[r['case'],r['split'],r['width'],r['status'],r.get('lut_valid','-'),*[pct(r,k) for k in ('nonlinear_fraction','balanced_fraction','mean_normalized_nl','ff_fraction')]])))
        if r.get('error'):lines.append('  '+r['error'])
    lines+=['','Riepilogo: '+json.dumps(report['summary']),'','HOLDOUT: 1 riferimento XTEA didattico indipendente e 4 controlli aggiuntivi, ripetuti per larghezza.']
    for w,c in e['holdout_counts'].items():lines.append('LUT'+w+': '+json.dumps(c))
    lines+=['','LEAVE-ONE-OUT sui 10 riferimenti originali (esplorativo, non holdout):']
    for w,c in e['reference_loo_counts'].items():lines.append('LUT'+w+': '+json.dumps(c))
    lines+=['','VARIAZIONE PROFILO VS LUT4 (distanza L1 media):']
    for r in e['cross_width_drift']:lines.append(f"{r['case']} LUT{r['width']}: {r['distance']:.6f}")
    lines+=['','Limiti: distanza media assoluta su 5 metriche, pesi uguali, nessuna soglia addestrata.','Il confronto e binario e sperimentale; non identifica famiglie o algoritmi.','Le quattro sintesi di uno stesso circuito non sono campioni indipendenti. Un solo nuovo positivo; nessun test funzionale XTEA.','Nessun netlist proprietario, chiave, CHIPID o licenza analizzato. Yosys LUT3-6 non equivale a Quartus/Cyclone V.']
    (out/'benchmark_step5.txt').write_text('\n'.join(lines)+'\n')

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step3',nargs='?',type=Path,default=Path.home()/'Documents'/'FPGA_Analyzer_Integrato'/'Step3');p.add_argument('--selftest',action='store_true');p.add_argument('--output-dir',type=Path,default=Path.home()/'Documents'/'FPGA_Analyzer_Integrato'/'Step5');args=p.parse_args(argv);selftest()
    if args.selftest:return 0
    yosys=shutil.which('yosys');
    if not yosys:print('ERRORE: yosys non trovato');return 2
    try:run=choose_run(args.step3);old=json.loads((run/'benchmark_step3.json').read_text());version=subprocess.check_output([yosys,'-V'],text=True).strip()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:print('ERRORE:',e);return 2
    now=dt.datetime.now().astimezone();out=args.output_dir.expanduser().resolve()/now.strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    report={'timestamp':now.isoformat(),'yosys':version,'step3_yosys':old.get('yosys'),'step3_run':str(run),'step3_report_sha256':digest(run/'benchmark_step3.json'),'scope':'Benchmark pubblico/didattico di stabilita LUT3-6. Nessuna identificazione algoritmica.','features':list(FEATURES),'rows':[],'sources':{}}
    index={(r['case'],r['mode']):r for r in old['rows']}
    try:
        for case,(top,names,group) in (BASE|EXTRA).items():
            print(f'[{dt.datetime.now():%H:%M:%S}] {case}',flush=True)
            err=None
            try:top,fs,group,meta=sources(case,run,old);report['sources'][case]=meta
            except (OSError,ValueError,KeyError) as e:err=str(e)
            for w in WIDTHS:
                r={'case':case,'group':group,'split':'reference' if case in BASE else 'holdout','width':w}
                try:
                    if err:raise ValueError(err)
                    r.update(synth(top,fs,w,out/'work'/case/f'lut{w}',yosys));r['status']='OK'
                    if case in BASE and w==4:
                        prior=index.get((case,'lut4'),{});r['step3_lut4_count_match']=r['lut_total']==prior.get('lut_cells')
                    print(f"  LUT{w}: {r['lut_valid']} LUT valide",flush=True)
                except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as e:r.update(status='ERRORE',error=str(e));print(f'  LUT{w}: ERRORE – {e}',flush=True)
                report['rows'].append(r)
            export(out,report)
    finally:export(out,report);print('\nReport salvati in:',out,flush=True)
    return int(report['summary']['errors']>0 or report['summary']['processed']!=report['summary']['expected'])
if __name__=='__main__':sys.exit(main())
''')

# ===== Interfaccia unificata e CLI =====
import contextlib
import datetime
import os
import queue
import shutil
import subprocess
import sys
import threading
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
step1 = sys.modules['fpga_crypto_analyzer']
step2 = sys.modules['step2']
step3 = sys.modules['step3']
step4 = sys.modules['step4']
step5 = sys.modules['step5']

os.environ['PATH'] = '/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:' + os.environ.get('PATH','')
DEFAULT_OUT = Path.home() / 'Documents' / 'FPGA_Analyzer_Integrato'

class QueueStream:
    def __init__(self, events): self.events=events
    def write(self, text):
        if text: self.events.put(('log',text))
        return len(text)
    def flush(self): pass

class Application:
    def __init__(self, root):
        self.root=root; self.running=False; self.events=queue.Queue(); self.controls=[]
        root.title('FPGA Analyzer Integrato — Step 1–5');root.geometry('1150x780');root.minsize(900,600)
        top=ttk.Frame(root,padding=(12,10));top.pack(fill='x')
        ttk.Label(top,text='FPGA Analyzer Integrato',font=('TkDefaultFont',20,'bold')).pack(anchor='w')
        ttk.Label(top,text='Inventario RTL in sola lettura • laboratorio pubblico e didattico • nessuna identificazione automatica di algoritmi').pack(anchor='w')
        book=ttk.Notebook(root);book.pack(fill='both',expand=True,padx=10,pady=(0,10))
        rtl=ttk.Frame(book);bench=ttk.Frame(book,padding=12);book.add(rtl,text='1 · Analisi RTL e confronto');book.add(bench,text='2–5 · Benchmark e LUT')
        self.rtl=step1.gui(rtl)
        self.source=tk.StringVar();self.destination=tk.StringVar(value=str(DEFAULT_OUT));self.status=tk.StringVar(value='Pronto')
        self.mode=tk.StringVar(value='5');self.public=tk.BooleanVar(value=False);self.controls_only=tk.BooleanVar(value=False)
        bench.columnconfigure(0,weight=1);bench.rowconfigure(8,weight=1)
        ttk.Label(bench,text='Seleziona un benchmark',font=('TkDefaultFont',14,'bold')).grid(row=0,column=0,columnspan=3,sticky='w')
        modes=ttk.Frame(bench);modes.grid(row=1,column=0,columnspan=3,sticky='ew',pady=6)
        for value,label in [('2','Step 2 · Test lessicale'),('3','Step 3 · Sintesi Yosys'),('4','Step 4 · Matematica LUT'),('5','Step 5 · LUT3–6 e holdout')]:
            b=ttk.Radiobutton(modes,text=label,variable=self.mode,value=value,command=self.sync_mode);b.pack(side='left',padx=(0,12));self.controls.append(b)
        options=ttk.Frame(bench);options.grid(row=2,column=0,columnspan=3,sticky='w',pady=4)
        self.public_check=ttk.Checkbutton(options,text='Step 2: scarica anche i quattro sorgenti pubblici',variable=self.public);self.public_check.pack(side='left',padx=(0,14))
        self.control_check=ttk.Checkbutton(options,text='Step 3: solo controlli locali (senza download)',variable=self.controls_only);self.control_check.pack(side='left')
        self.controls += [self.public_check,self.control_check]
        ttk.Label(bench,text='Step 4/5: cartella Step 3 oppure singola esecuzione (con report e work)').grid(row=3,column=0,columnspan=3,sticky='w')
        source=ttk.Entry(bench,textvariable=self.source);source.grid(row=4,column=0,columnspan=2,sticky='ew',pady=(4,9));sb=ttk.Button(bench,text='Scegli…',command=lambda:self.choose(self.source));sb.grid(row=4,column=2,padx=8)
        self.source_widgets=[source,sb];self.controls+=self.source_widgets
        ttk.Label(bench,text='Destinazione risultati (fuori dalla cartella dell’app)').grid(row=5,column=0,columnspan=3,sticky='w')
        dest=ttk.Entry(bench,textvariable=self.destination);dest.grid(row=6,column=0,columnspan=2,sticky='ew',pady=4);db=ttk.Button(bench,text='Scegli…',command=lambda:self.choose(self.destination));db.grid(row=6,column=2,padx=8);self.controls += [dest,db]
        bar=ttk.Frame(bench);bar.grid(row=7,column=0,columnspan=3,sticky='ew',pady=8)
        start=ttk.Button(bar,text='Avvia benchmark',command=lambda:self.start(False));start.pack(side='left');test=ttk.Button(bar,text='Autotest tutti',command=lambda:self.start(True));test.pack(side='left',padx=8);self.controls += [start,test]
        ttk.Button(bar,text='Apri risultati',command=self.open_results).pack(side='right')
        self.log=ScrolledText(bench,wrap='word',font=('TkFixedFont',11),state='disabled');self.log.grid(row=8,column=0,columnspan=3,sticky='nsew')
        self.progress=ttk.Progressbar(bench,mode='indeterminate');self.progress.grid(row=9,column=0,columnspan=3,sticky='ew',pady=(8,4));ttk.Label(bench,textvariable=self.status).grid(row=10,column=0,columnspan=3,sticky='w')
        self.sync_mode();root.protocol('WM_DELETE_WINDOW',self.close);root.after(100,self.poll)
        self.append('Yosys: '+(shutil.which('yosys') or 'non trovato (brew install yosys)')+'\n')
        self.append('Step 1 e autotest non richiedono Yosys. Step 2 locale e Step 4 non richiedono Internet. Step 3 completo scarica solo riferimenti pubblici.\n')
    def sync_mode(self):
        if self.running:return
        mode=self.mode.get();self.public_check.configure(state='normal' if mode=='2' else 'disabled');self.control_check.configure(state='normal' if mode=='3' else 'disabled')
        for w in self.source_widgets:w.configure(state='normal' if mode in ('4','5') else 'disabled')
    def append(self,text):
        self.log.configure(state='normal');self.log.insert('end',text);self.log.see('end');self.log.configure(state='disabled')
    def choose(self,var):
        p=Path(var.get()).expanduser();v=filedialog.askdirectory(initialdir=str(p if p.is_dir() else Path.home()),parent=self.root)
        if v:var.set(v)
    def start(self,autotest):
        if self.running:return
        mode=self.mode.get();public=self.public.get();controls_only=self.controls_only.get();src=None;out=None
        if not autotest:
            try:
                if not self.destination.get().strip():raise ValueError('Seleziona la destinazione')
                out=Path(self.destination.get()).expanduser().resolve()
                if mode in ('3','5') and not shutil.which('yosys'):raise ValueError('Yosys non trovato: brew install yosys')
                if mode in ('4','5'):
                    if not self.source.get().strip():raise ValueError('Seleziona una cartella Step 3 completa')
                    src=step4.choose_run(Path(self.source.get()))
                    if out==src or src in out.parents:raise ValueError('Destinazione dentro la singola esecuzione Step 3 non consentita')
                if mode=='3' and not controls_only and not messagebox.askyesno('Download riferimenti pubblici','Step 3 completo scarica i quattro repository pubblici. Continuare?',parent=self.root):return
                out.mkdir(parents=True,exist_ok=True)
            except (OSError,ValueError,RuntimeError) as e:messagebox.showerror('Errore',str(e),parent=self.root);return
        self.running=True
        for w in self.controls:w.configure(state='disabled')
        self.progress.start(12);self.status.set('Autotest in corso' if autotest else f'Step {mode} in corso');self.append('\n--- '+('Autotest tutti' if autotest else 'Step '+mode)+' ---\n')
        threading.Thread(target=self.worker,args=(mode,autotest,src,out,public,controls_only),daemon=True).start()
    def worker(self,mode,autotest,src,out,public,controls_only):
        stream=QueueStream(self.events);code=0;new_source=None
        try:
            with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
                if autotest:code=run_selftests()
                elif mode=='2':
                    dest=out/'Step2'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');dest.mkdir(parents=True)
                    args=['--report',str(dest/'benchmark_step2.txt'),'--json',str(dest/'benchmark_step2.json')]+(['--public'] if public else [])
                    code=step2.main(args) or 0;print('Report salvati in:',dest)
                elif mode=='3':
                    dest=out/'Step3';code=step3.main(['--output-dir',str(dest)]+(['--controls-only'] if controls_only else []))
                    if code==0 and not controls_only:new_source=str(dest)
                elif mode=='4':code=step4.main([str(src),'--output-dir',str(out/'Step4')])
                else:code=step5.main([str(src),'--output-dir',str(out/'Step5')])
        except Exception:
            self.events.put(('log',traceback.format_exc()));code=1
        self.events.put(('done',(code,new_source)))
    def poll(self):
        try:
            for _ in range(250):
                kind,value=self.events.get_nowait()
                if kind=='log':self.append(value)
                elif kind=='done':
                    code,src=value;self.running=False;self.progress.stop()
                    for w in self.controls:w.configure(state='normal')
                    self.sync_mode()
                    if src:self.source.set(src)
                    self.status.set('Completato senza errori' if code==0 else f'Terminato con errori ({code}); controlla il log')
        except queue.Empty:pass
        self.root.after(100,self.poll)
    def open_results(self):
        p=Path(self.destination.get()).expanduser()
        if not p.is_dir():messagebox.showinfo('Risultati','Nessuna cartella risultati ancora creata',parent=self.root);return
        try:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(p)])
        except OSError as e:messagebox.showerror('Errore',str(e),parent=self.root)
    def close(self):
        if self.running or self.rtl['busy']():messagebox.showinfo('Operazione in corso','Concludi il benchmark o annulla l’inventario RTL prima di chiudere.',parent=self.root);return
        self.root.destroy()

def run_selftests():
    import tempfile
    import hashlib
    import json
    import csv
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'a.v';q=Path(d)/'b.v';data=b'module example(input wire a, output wire y);\nassign y = a;\nendmodule\n';p.write_bytes(data);q.write_bytes(data)
        rows=[step1.analyze(p),step1.analyze(q)];assert rows[0]['sha256']==hashlib.sha256(data).hexdigest();assert rows[0]['counts']['moduli']==1
        assert rows[0]['counts']['assign']==1;assert len(step1.paths_for([d]))==2
        step1.save_report(Path(d)/'report.txt',rows);step1.save_report(Path(d)/'report.json',rows,True);step1.save_csv(Path(d)/'report.csv',rows)
        assert json.loads((Path(d)/'report.json').read_text())[1]['duplicate_of']==str(p)
        with (Path(d)/'report.csv').open(encoding='utf-8-sig') as f:assert len(list(csv.DictReader(f,delimiter=';')))==2
        try:step1.save_report(Path(d)/'report.txt',rows)
        except FileExistsError:pass
        else:raise AssertionError('Report sovrascritto')
        assert p.read_bytes()==q.read_bytes()==data
    print('Step 1: inventario, SHA-256, duplicati, TXT/JSON/CSV e sola lettura: OK')
    r=step2.run();assert len(r['rows'])==14;assert r['groups']['label_presente']=={'correct':4,'total':4};assert r['groups']['label_assente']=={'correct':0,'total':4};assert r['groups']['non_crittografico']=={'correct':5,'total':6};print('Step 2: 14 casi, risultati originali riprodotti (inclusi errori euristici)')
    step3.selftest();step4.selftest();step5.selftest();return 0

def main():
    args=sys.argv[1:]
    if args==['--selftest']:return run_selftests()
    if args and args[0] in ('--step1','--step2','--step3','--step4','--step5'):
        engines={'--step1':step1,'--step2':step2,'--step3':step3,'--step4':step4,'--step5':step5};return engines[args[0]].main(args[1:]) or 0
    if args and args!=['--gui-smoke-test']:
        print('Uso: fpga_analyzer_integrato.py [--selftest | --step1 ... | --step2 ... | --step3 ... | --step4 ... | --step5 ...]');return 2
    root=tk.Tk();app=Application(root)
    if args==['--gui-smoke-test']:root.after(250,root.destroy)
    root.mainloop();return 0
if __name__=='__main__':sys.exit(main())
