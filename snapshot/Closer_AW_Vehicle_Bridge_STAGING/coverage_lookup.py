import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
def search(rows,query='',status='All'):
    words=query.casefold().split()
    return sorted((r for r in rows if all(w in (r['part']+' '+r.get('aliases','')).casefold() for w in words) and (status=='All' or r['status']==status)),key=lambda r:r['part'].casefold())
def open_lookup(root):
    try:
        datasets=[json.loads(Path(__file__).with_name('coverage_'+n+'.json').read_text(encoding='utf-8')) for n in ('executive','premium','signature')]
        data=datasets[0]
    except (OSError,ValueError) as exc:
        messagebox.showerror('Coverage unavailable',str(exc),parent=root); return
    w=tk.Toplevel(root); w.title('Closer AW - Coverage Lookup'); w.geometry('740x530'); w.transient(root)
    f=ttk.Frame(w,padding=12); f.pack(fill='both',expand=True)
    plan=ttk.Combobox(f,values=[d['plan'] for d in datasets],state='readonly'); plan.pack(fill='x'); plan.current(0)
    q=tk.StringVar(master=w); status=tk.StringVar(master=w,value='All')
    ttk.Label(f,text='Search component:').pack(anchor='w')
    entry=ttk.Entry(f,textvariable=q); entry.pack(fill='x',pady=4)
    ttk.Combobox(f,textvariable=status,values=['All','eligible','excluded','verify'],state='readonly').pack(fill='x')
    host=ttk.Frame(f); host.pack(fill='both',expand=True,pady=6)
    tree=ttk.Treeview(host,columns=('part','status','page'),show='headings')
    for col,title,width in [('part','Component',300),('status','Coverage status',220),('page','Page',65)]:
        tree.heading(col,text=title); tree.column(col,width=width)
    for tag,color in [('eligible','#147d32'),('excluded','#b42318'),('verify','#946200')]: tree.tag_configure(tag,foreground=color)
    scroll=ttk.Scrollbar(host,command=tree.yview); tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right',fill='y'); tree.pack(side='left',fill='both',expand=True)
    info=ttk.Label(f,wraplength=690,justify='left'); info.pack(fill='x')
    labels={'eligible':'\u2713 Potentially covered','excluded':'\u2717 Not covered','verify':'\u26a0 Verify coverage'}
    def refresh(*args):
        data=datasets[plan.current()]
        tree.delete(*tree.get_children())
        for r in search(data['rows'],q.get(),status.get()):
            tree.insert('', 'end',values=(r['part'],labels[r['status']],r['page']),tags=(r['status'],))
        info.config(text='Sample '+data['form']+' | Green is not guaranteed coverage. Prior authorization required.' if tree.get_children() else 'No match. Verify with administrator; do not assume coverage.')
    q.trace_add('write',refresh); status.trace_add('write',refresh)
    plan.bind('<<ComboboxSelected>>',refresh)
    refresh(); entry.focus_set()
    w.lookup_plan=plan; w.lookup_query=q; w.lookup_filter=status; w.lookup_tree=tree
    return w
