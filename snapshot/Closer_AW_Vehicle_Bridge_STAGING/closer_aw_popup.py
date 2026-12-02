"""Closer AW manual draft preview; on-demand NHTSA search."""
import json
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import os
import shutil
import tempfile
from datetime import datetime, timezone
import vehicle_bridge
from bbb_lookup import BBBLookupWindow, PROVIDERS, company_search_url
import webbrowser
ROOT=Path(__file__).resolve().parent.parent/'Closer_AW_Rebuttal_Library'
KEYS={'1':'cant_afford_it','2':'think_about_it','3':'callback_request','4':'not_interested','5':'why_calling','6':'already_covered','7':'care_for_car','8':'send_information','0':'on_budget'}
REFUSALS=('do not call','don\'t call','stop calling','remove me from your list','not interested, goodbye')
def load():
    catalog=json.loads((ROOT/'catalog.json').read_text(encoding='utf-8-sig'))
    cfg=json.loads((ROOT/'03_Popup_Config'/'popup_order.json').read_text(encoding='utf-8-sig'))
    assert cfg['active_in_live_copilot'] is False
    records={r['id']:r for r in catalog['rebuttals']}
    for r in records.values():
        assert r['status']=='draft'
        path=(ROOT/r['file']).resolve()
        assert ROOT.resolve() in path.parents and path.is_file()
    return cfg['objections'],records
def add_rebuttal_draft(library, objection_id, title, body):
    """Add a draft to one objection. Never modify an existing rebuttal."""
    from uuid import uuid4
    import re
    title=title.strip()
    body=body.strip()
    if not title or len(title)>120 or not body or len(body.encode('utf-8'))>100000:
        raise ValueError('Enter a title (up to 120 characters) and rebuttal (under 100 KB).')
    catalog_path=library/'catalog.json'
    order_path=library/'03_Popup_Config'/'popup_order.json'
    catalog_bytes=catalog_path.read_bytes()
    order_bytes=order_path.read_bytes()
    catalog=json.loads(catalog_bytes.decode('utf-8-sig'))
    order=json.loads(order_bytes.decode('utf-8-sig'))
    if order.get('active_in_live_copilot') is not False:
        raise ValueError('Cannot modify a live rebuttal configuration.')
    if objection_id not in order['objections']:
        raise ValueError('Unknown objection category.')
    rid='USR-'+uuid4().hex[:16].upper()
    path=library/'01_Drafts'/'Additional_Rebuttals'/objection_id/(rid+'.txt')
    relative=path.relative_to(library).as_posix()
    record={'id':rid,'objection_id':objection_id,'title':title,'file':relative,
            'status':'draft','approved_by':None,'approved_at':None}
    catalog['rebuttals'].append(record)
    group=order['objections'][objection_id]
    if not group.get('secondary_id'):
        group['secondary_id']=rid
    else:
        group.setdefault('reserve_ids',[]).append(rid)
    # The two metadata files are replaced only after the text file is created.
    # If either replacement fails, restore both original metadata files.
    path.parent.mkdir(parents=True,exist_ok=True)
    pending=[]
    created=False
    try:
        with path.open('x',encoding='utf-8') as f:
            f.write(body+'\n')
        created=True
        for target,data in ((catalog_path,catalog),(order_path,order)):
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target.parent,
                    prefix='.closer-',suffix='.tmp',delete=False) as f:
                pending.append(Path(f.name))
                json.dump(data,f,indent=2,ensure_ascii=False)
                f.write('\n')
        os.replace(pending[0],catalog_path)
        os.replace(pending[1],order_path)
    except Exception:
        # Restore exact originals if a later operation fails.
        # The isolated library is the only intended target.
        if created:
            try:
                catalog_path.write_bytes(catalog_bytes)
                order_path.write_bytes(order_bytes)
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    finally:
        for item in pending:
            item.unlink(missing_ok=True)
    return record

class App:
    def __init__(self,root):
        self.root=root
        self.groups,self.records=load()
        self.hotkeys=self.load_hotkeys()
        self.language_file=ROOT/"03_Popup_Config"/"language.txt"
        self.language="es" if self.language_file.exists() and self.language_file.read_text().strip()=="es" else "en"
        self.spanish_titles=json.loads((ROOT/"01_Drafts"/"Spanish"/"titles.json").read_text(encoding="utf-8"))
        self.current=None
        self.index=0
        self.inline_editing=False
        self.inline_original=None
        self.inline_record=None
        self.bbb_window=None
        self.library_window=None
        root.title('Closer AW — OFFLINE DRAFT PREVIEW')
        root.geometry('800x740')
        root.attributes('-topmost',True)
        frame=ttk.Frame(root,padding=14);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='DRAFT PREVIEW ONLY — NOT APPROVED FOR LIVE CALLS',foreground='#a32727',font=('Segoe UI',12,'bold')).pack(anchor='w')
        ttk.Label(frame,text='Manual selection only. Keys work inside this window. No speech capture or global shortcuts.').pack(anchor='w',pady=5)
        self.language_button=ttk.Button(frame,text="English / Espa\u00f1ol",command=self.toggle_language)
        self.language_button.pack(anchor="e")
        self.keypad_frame=ttk.Frame(frame);self.keypad_frame.pack(fill='x',pady=8)
        self.render_keypad()
        self.heading=ttk.Label(frame,text='Select an objection to preview',font=('Segoe UI',15,'bold'));self.heading.pack(anchor='w',pady=8)
        self.body=tk.Text(frame,wrap='word',font=('Segoe UI',13),height=9,spacing2=7)
        self.body.pack(fill='both',expand=True)
        self.body.config(state='disabled')
        controls=ttk.Frame(frame);controls.pack(fill='x',pady=8)
        ttk.Button(controls,text='Previous ←',command=lambda:self.shift(-1)).pack(side='left')
        ttk.Button(controls,text='Next →',command=lambda:self.shift(1)).pack(side='left',padx=8)
        ttk.Button(controls,text='Rebuttal Library',command=self.open_library).pack(side='left',padx=8)
        ttk.Button(controls,text='Edit Draft',command=self.edit_inline).pack(side='left',padx=8)
        ttk.Button(controls,text='Save Draft',command=self.save_inline).pack(side='left',padx=8)
        ttk.Button(controls,text='Refusal / Opt-out — CLEAR',command=self.clear).pack(side='right')
        warranty_row=ttk.Frame(frame); warranty_row.pack(fill='x',pady=3)
        ttk.Label(warranty_row,text='Third-Party Warranty:').pack(side='left')
        self.warranty_provider=ttk.Combobox(warranty_row,values=PROVIDERS,state='normal',width=25)
        self.warranty_provider.current(0)
        self.warranty_provider.pack(side='left',padx=5)
        ttk.Button(warranty_row,text='Load Complaints & Reviews',command=self.search_warranty_provider).pack(side='left')
        from coverage_lookup import open_lookup
        ttk.Button(frame,text='Coverage Lookup',command=lambda:open_lookup(self.root)).pack(anchor='w',pady=3)
        self.status=ttk.Label(frame,text='No live integrations. Unassigned keys: 9.');self.status.pack(anchor='w')
        ttk.Separator(frame,orient='horizontal').pack(fill='x',pady=8)
        ttk.Label(frame,text='NHTSA Vehicle Complaints — public reports, NOT coverage eligibility',font=('Segoe UI',11,'bold')).pack(anchor='w')
        self.vehicle_label=ttk.Label(frame,text='Click Load Vehicle Complaints');self.vehicle_label.pack(anchor='w')
        manual=ttk.Frame(frame);manual.pack(fill='x',pady=3)
        self.year_entry=ttk.Entry(manual,width=7)
        self.make_entry=ttk.Entry(manual,width=14)
        self.model_entry=ttk.Entry(manual,width=16)
        for label,widget in (("Year",self.year_entry),("Make",self.make_entry),("Model",self.model_entry)):
            ttk.Label(manual,text=label).pack(side='left',padx=2)
            widget.pack(side='left',padx=2)
        self.lookup_button=ttk.Button(manual,text="Load Vehicle Complaints",command=self.load_vehicle_complaints)
        self.lookup_button.pack(side='left',padx=4)
        self.lookup_status=ttk.Label(frame,text="Enter year, make and model, then click Load Vehicle Complaints.",wraplength=760)
        self.lookup_status.pack(anchor='w')
        ttk.Label(frame,text="Reported issue categories (consumer allegations)",font=("Segoe UI",11,"bold")).pack(anchor="w")
        self.category_label=ttk.Label(frame,text="No complaint categories yet",wraplength=760,justify="left")
        self.category_label.pack(anchor="w",fill="x",pady=3)
        # Limit the NHTSA results height; scroll component rows rather than pushing
        # the lower vehicle controls outside the window.
        results_host=ttk.Frame(frame)
        results_host.pack(fill="x",pady=3)
        self.component_canvas=tk.Canvas(results_host,height=155,highlightthickness=0)
        component_scroll=ttk.Scrollbar(results_host,orient="vertical",command=self.component_canvas.yview)
        self.component_canvas.configure(yscrollcommand=component_scroll.set)
        self.component_canvas.pack(side="left",fill="x",expand=True)
        component_scroll.pack(side="right",fill="y")
        self.components_frame=ttk.Frame(self.component_canvas)
        self.component_window=self.component_canvas.create_window((0,0),window=self.components_frame,anchor="nw")
        self.components_frame.bind("<Configure>",lambda e:self.component_canvas.configure(scrollregion=self.component_canvas.bbox("all")))
        self.component_canvas.bind("<Configure>",lambda e:self.component_canvas.itemconfigure(self.component_window,width=e.width))
        self.details_visible=tk.BooleanVar(value=False)
        ttk.Checkbutton(frame,text="Show original complaint descriptions",variable=self.details_visible,command=self.toggle_details).pack(anchor="w")
        self.facts=tk.Text(frame,wrap='word',height=6,font=('Segoe UI',10))
        self.facts.pack(fill='x',pady=4)
        self.facts.pack_forget()
        self.facts.config(state='disabled')
        self.last_facts=None
        self.root.after(600,self.refresh_vehicle)

        # Bind at the Tk application level so focused child controls do not swallow hotkeys.
        # The handler filters events to this popup only and ignores editable text fields.
        root.bind_all('<Key>',self.key,add='+')
    def draft_path(self,record):
        candidate=ROOT/'01_Drafts'/'Spanish'/(record['id']+'.txt')
        if self.language=='es': return candidate.resolve()
        return (ROOT/record['file']).resolve()
    def translated_title(self,rid):
        return self.spanish_titles.get(rid,self.records[rid]['title']) if self.language=='es' else self.records[rid]['title']
    def group_title(self,oid):
        names={'cant_afford_it':'No puedo pagarlo','think_about_it':'Quiero pensarlo','callback_request':'Llame despues','not_interested':'No me interesa','why_calling':'Por que me llama','already_covered':'Ya tengo garantia','care_for_car':'Cuido mi vehiculo','send_information':'Envie informacion','on_budget':'Tengo un presupuesto'}
        return names.get(oid,self.groups[oid]['display_name']) if self.language=='es' else self.groups[oid]['display_name']
    def toggle_language(self):
        if self.library_window is not None and self.library_window.winfo_exists():
            messagebox.showinfo('Language','Close the rebuttal library before switching languages.',parent=self.root); return
        if not self.leave_inline(): return
        self.language='es' if self.language=='en' else 'en'
        self.language_file.write_text(self.language,encoding='ascii')
        self.render_keypad()
        if self.current: self.show()
        else: self.heading.config(text='Seleccione una objecion' if self.language=='es' else 'Select an objection to preview')
    def render_keypad(self):
        for child in self.keypad_frame.winfo_children():
            child.destroy()
        for col in range(5):
            self.keypad_frame.columnconfigure(col,weight=1,uniform='keypad')
        ttk.Style(self.root).configure('CompactKeypad.TButton',font=('Segoe UI',8),padding=(1,0))
        for i,digit in enumerate('1234567890'):
            target=self.hotkeys.get(digit)
            import textwrap
            title=self.group_title(target) if target in self.groups else self.translated_title(target) if target in self.records else ('Sin asignar' if self.language=='es' else 'Unassigned')
            label='\n'.join(textwrap.wrap(digit+' '+title,width=24))
            button=ttk.Button(self.keypad_frame,text=label,style='CompactKeypad.TButton',command=lambda d=digit:self.activate_digit(d),state='normal' if target else 'disabled')
            button.grid(row=i//5,column=i%5,sticky='ew',padx=1,pady=1)

    @staticmethod
    def default_hotkeys():
        return {key: oid for key,oid in KEYS.items()}

    @staticmethod
    def hotkey_file():
        return ROOT/'03_Popup_Config'/'hotkeys.json'

    def load_hotkeys(self):
        path=self.hotkey_file()
        if not path.is_file():
            return self.default_hotkeys()
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(data,dict) or set(data)-set('0123456789'):
            raise ValueError('Invalid hotkeys configuration')
        for key,target in data.items():
            if not isinstance(target,str) or (target not in self.groups and target not in self.records):
                raise ValueError('Invalid assignment for hotkey '+key)
        return data

    def open_library(self):
        """Browse catalogued draft rebuttals without altering approval state."""
        if self.library_window is not None and self.library_window.winfo_exists():
            self.library_window.lift()
            self.library_window.focus_set()
            return
        window=tk.Toplevel(self.root)
        self.library_window=window
        window.title('Closer AW - Rebuttal Library (Drafts Only)')
        window.geometry('650x450')
        window.transient(self.root)
        frame=ttk.Frame(window,padding=12)
        frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='REBUTTAL LIBRARY - OFFLINE DRAFTS ONLY',foreground='#a32727').pack(anchor='w')
        ttk.Label(frame,text='Choose a rebuttal, edit its draft, assign a number, then Save.').pack(anchor='w',pady=(2,8))
        entries=[]
        for oid,group in self.groups.items():
            for rid in [group['primary_id'],group.get('secondary_id'),*(group.get('reserve_ids') or [])]:
                if rid and rid in self.records:
                    entries.append((oid,rid,f"{self.group_title(oid)}  |  {self.translated_title(rid)}  [{rid}]"))
        if not entries:
            ttk.Label(frame,text='No configured rebuttals.').pack()
            return
        choices={label:(oid,rid) for oid,rid,label in entries}
        chosen=tk.StringVar(value=entries[0][2])
        ttk.Label(frame,text='Select rebuttal').pack(anchor='w')
        selector=ttk.Combobox(frame,textvariable=chosen,values=list(choices),state='readonly')
        selector.pack(fill='x',pady=(2,8))
        ttk.Label(frame,text='Rebuttal text').pack(anchor='w')
        editor=tk.Text(frame,wrap='word',height=12,undo=True,font=('Segoe UI',11))
        editor.pack(fill='both',expand=True,pady=4)
        editor.config(state='disabled')
        row=ttk.Frame(frame)
        row.pack(fill='x',pady=5)
        edit_button=ttk.Button(row,text='Edit')
        edit_button.pack(side='left')
        ttk.Label(row,text='Assign key:').pack(side='left',padx=(18,4))
        key_choice=tk.StringVar(value='Unassigned')
        key_selector=ttk.Combobox(row,textvariable=key_choice,state='readonly',width=13,
                                  values=['Unassigned']+[str(n) for n in range(10)])
        key_selector.pack(side='left')
        info=ttk.Label(frame,text='All scripts remain unapproved drafts.')
        info.pack(anchor='w',pady=4)
        state={'id':None,'original':None,'editing':False,'initial_key':None}
        def selected_key(rid):
            for k,target in self.hotkeys.items():
                if target==rid:
                    return k
            return 'Unassigned'
        def load_selection():
            oid,rid=choices[chosen.get()]
            record=self.records[rid]
            path=self.draft_path(record)
            original=path.read_bytes()
            state.update(id=rid,original=original,editing=False,initial_key=selected_key(rid))
            editor.config(state='normal')
            editor.delete('1.0','end')
            editor.insert('1.0',original.decode('utf-8-sig'))
            editor.config(state='disabled')
            edit_button.config(text='Edit')
            key_choice.set(state['initial_key'])
            info.config(text=f'{rid} | DRAFT | Changes are saved only when you press Save')
        def has_edits():
            return (state['editing'] and editor.get('1.0','end-1c')!=state['original'].decode('utf-8-sig')) or key_choice.get()!=state['initial_key']
        def switch(event=None):
            if has_edits() and not messagebox.askyesno('Discard changes?','Discard unsaved changes?',parent=window):
                selector.set(next(label for label,(_,rid) in choices.items() if rid==state['id']))
                return
            load_selection()
        def enable_edit():
            if not state['editing']:
                state['editing']=True
                editor.config(state='normal')
                edit_button.config(text='Editing')
                editor.focus_set()
        edit_button.config(command=enable_edit)
        selector.bind('<<ComboboxSelected>>',switch)
        def save():
            oid,rid=choices[chosen.get()]
            record=self.records[rid]
            path=self.draft_path(record)
            if record['status']!='draft' or (ROOT/'01_Drafts').resolve() not in path.parents or path.suffix.lower()!='.txt' or not path.is_file():
                messagebox.showerror('Protected','Only catalogued draft files can be edited.',parent=window)
                return
            proposed=editor.get('1.0','end-1c') if state['editing'] else state['original'].decode('utf-8-sig')
            payload=proposed.encode('utf-8')
            if not proposed.strip() or len(payload)>100000:
                messagebox.showerror('Invalid draft','Rebuttal must be nonempty and under 100 KB.',parent=window)
                return
            if path.read_bytes()!=state['original']:
                messagebox.showerror('Conflict','Draft changed on disk. Reopen the library.',parent=window)
                return
            key=key_choice.get()
            if key!='Unassigned' and key not in '0123456789':
                messagebox.showerror('Invalid key','Select a number from 0 to 9.',parent=window)
                return
            old_owner=self.hotkeys.get(key)
            if key!='Unassigned' and old_owner not in (None,rid):
                other=self.records.get(old_owner)
                description=other['title'] if other else self.groups[old_owner]['display_name']
                if not messagebox.askyesno('Replace key?',f'Key {key} currently opens "{description}". Replace it?',parent=window):
                    return
            if not has_edits():
                info.config(text='No changes to save.')
                return
            if not messagebox.askyesno('Save offline draft','Save draft edits and key assignment in the isolated library? Nothing goes live.',parent=window):
                return
            new_mapping={k:v for k,v in self.hotkeys.items() if v!=rid}
            if key!='Unassigned':
                new_mapping[key]=rid
            tmp=None
            try:
                if state['editing'] and payload!=state['original'].decode('utf-8-sig').encode('utf-8'):
                    archive=ROOT/'04_Archive'/'editor_history'
                    archive.mkdir(parents=True,exist_ok=True)
                    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                    with (archive/(rid+'_'+stamp+'.txt')).open('xb') as backup:
                        backup.write(state['original'])
                    with tempfile.NamedTemporaryFile(mode='wb',dir=path.parent,prefix='.draft-',suffix='.tmp',delete=False) as handle:
                        tmp=Path(handle.name)
                        handle.write(payload)
                    os.replace(tmp,path)
                    tmp=None
                config=self.hotkey_file()
                with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=config.parent,prefix='.keys-',suffix='.tmp',delete=False) as handle:
                    tmp=Path(handle.name)
                    json.dump(new_mapping,handle,indent=2)
                os.replace(tmp,config)
                tmp=None
                self.hotkeys=new_mapping
                self.render_keypad()
                if self.current==oid and self.ids()[self.index]==rid:
                    self.show()
                load_selection()
                info.config(text=f'Saved draft / hotkey: {key}. Live deployment remains disabled.')
            except OSError as exc:
                messagebox.showerror('Save failed',str(exc),parent=window)
            finally:
                if tmp is not None:
                    tmp.unlink(missing_ok=True)
        actions=ttk.Frame(frame)
        actions.pack(fill='x',pady=5)
        ttk.Button(actions,text='Save',command=save).pack(side='left')
        def add_option():
            if has_edits():
                messagebox.showwarning('Unsaved changes','Save or discard your edits before adding another rebuttal.',parent=window)
                return
            dialog=tk.Toplevel(window)
            dialog.title('Add Rebuttal Option - Draft')
            dialog.geometry('580x465')
            dialog.transient(window)
            dialog.grab_set()
            panel=ttk.Frame(dialog,padding=12)
            panel.pack(fill='both',expand=True)
            ttk.Label(panel,text='Add a second or additional rebuttal to an objection').pack(anchor='w',pady=(0,8))
            ttk.Label(panel,text='Objection category').pack(anchor='w')
            labels={v['display_name']:oid for oid,v in self.groups.items()}
            group_pick=tk.StringVar(value=self.groups[choices[chosen.get()][0]]['display_name'])
            ttk.Combobox(panel,textvariable=group_pick,values=list(labels),state='readonly').pack(fill='x',pady=(2,9))
            ttk.Label(panel,text='Rebuttal title').pack(anchor='w')
            title_entry=ttk.Entry(panel)
            title_entry.pack(fill='x',pady=(2,9))
            ttk.Label(panel,text='New rebuttal wording').pack(anchor='w')
            content=tk.Text(panel,wrap='word',height=10,undo=True)
            content.pack(fill='both',expand=True,pady=(2,9))
            ttk.Label(panel,text='Draft only. Existing primary rebuttal will not be replaced.').pack(anchor='w')
            bottom=ttk.Frame(panel)
            bottom.pack(fill='x',pady=6)
            def create():
                if not messagebox.askyesno('Add rebuttal draft','Create a new offline draft option under this objection?',parent=dialog):
                    return
                try:
                    record=add_rebuttal_draft(ROOT,labels[group_pick.get()],title_entry.get(),content.get('1.0','end-1c'))
                except (ValueError,OSError,KeyError) as exc:
                    messagebox.showerror('Could not add rebuttal',str(exc),parent=dialog)
                    return
                self.groups,self.records=load()
                if self.current in self.groups:
                    self.index=min(self.index,len(self.ids())-1)
                dialog.destroy()
                window.destroy()
                self.library_window=None
                self.open_library()
                messagebox.showinfo('Draft added','Added '+record['title']+' as another rebuttal option. Use Previous / Next to browse it.',parent=self.library_window)
            ttk.Button(bottom,text='Save New Rebuttal',command=create).pack(side='left')
            ttk.Button(bottom,text='Cancel',command=dialog.destroy).pack(side='left',padx=8)
        ttk.Button(actions,text='+ Add Rebuttal',command=add_option).pack(side='left',padx=8)
        def show_selected():
            if has_edits():
                messagebox.showwarning('Unsaved changes','Save or discard changes before opening this rebuttal.',parent=window)
                return
            oid,rid=choices[chosen.get()]
            if not self.leave_inline():
                return
            self.current=oid
            self.index=self.ids().index(rid)
            self.show()
            self.root.lift()
        ttk.Button(actions,text='Show in Popup',command=show_selected).pack(side='left',padx=8)
        def close():
            if not has_edits() or messagebox.askyesno('Discard changes?','Close without saving changes?',parent=window):
                window.destroy()
        ttk.Button(actions,text='Close',command=close).pack(side='left')
        window.protocol('WM_DELETE_WINDOW',close)
        load_selection()

    def search_warranty_provider(self):
        try:
            url=company_search_url(self.warranty_provider.get())
            if not webbrowser.open(url):
                messagebox.showwarning('Browser','Unable to open BBB search.',parent=self.root)
        except (ValueError,OSError) as exc:
            messagebox.showwarning('Warranty lookup',str(exc),parent=self.root)

    def open_third_party(self):
        if self.bbb_window is not None and self.bbb_window.window.winfo_exists():
            self.bbb_window.window.lift()
            self.bbb_window.company.focus_set()
            return
        self.bbb_window=BBBLookupWindow(self.root)

    def refresh_vehicle(self):
        state=vehicle_bridge.snapshot()
        signature=(state['year'],state['make'],state['model'],state['status'],tuple(state['complaints']),repr(state.get('component_issues',{})))
        if signature!=self.last_facts:
            self.last_facts=signature
            self.vehicle_label.config(text=' '.join([state['year'],state['make'],state['model']]).strip() or 'Click Load Vehicle Complaints')
            self.category_label.config(text=state['status'])
            self.render_component_issues(state.get('component_issues',{}))
            message=state['status']+'\n\n'
            message+='\n\n'.join(f'{i}. {item}' for i,item in enumerate(state['complaints'],1))
            message+='\n\nConsumer-submitted complaints are not verified defect rates or warranty coverage guarantees.'
            self.facts.config(state='normal')
            self.facts.delete('1.0','end')
            self.facts.insert('1.0',message)
            self.facts.config(state='disabled')
        self.root.after(600,self.refresh_vehicle)
    def render_component_issues(self, issues):
        for child in self.components_frame.winfo_children():
            child.destroy()
        columns=ttk.Frame(self.components_frame)
        columns.pack(fill="x",expand=True)
        columns.columnconfigure(0,weight=1)
        columns.columnconfigure(1,weight=1)
        for col,(key,title) in enumerate((("mechanical","Mechanical complaints"),("electrical","Electrical complaints"))):
            panel=ttk.Frame(columns,padding=(3,2))
            panel.grid(row=0,column=col,sticky="nsew",padx=(0 if col==0 else 8,0))
            items=issues.get(key,[])
            if not items: continue
            ttk.Label(panel,text=title,font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(2,3))
            for item in items:
                block=ttk.Frame(panel); block.pack(anchor="w",fill="x",pady=(0,5))
                ttk.Label(block,text=f"• {item['name']} ({item['reports']} reports)",font=("Segoe UI",9,"bold"),wraplength=350).pack(anchor="w")
                cost=item.get("repair_cost") or {}
                fields=("parts_low","parts_high","labor_low","labor_high","total_low","total_high")
                if all(isinstance(cost.get(k),(int,float)) for k in fields):
                    parts=f"{chr(36)}{cost['parts_low']:,.0f}–{chr(36)}{cost['parts_high']:,.0f}"
                    labor=f"{chr(36)}{cost['labor_low']:,.0f}–{chr(36)}{cost['labor_high']:,.0f}"
                    total=f"{chr(36)}{cost['total_low']:,.0f}–{chr(36)}{cost['total_high']:,.0f}"
                    ttk.Label(block,text=f"Parts {parts}  |  Labor {labor}",foreground="#555",wraplength=350).pack(anchor="w")
                    ttk.Label(block,text=f"Estimated total {total} USD",font=("Segoe UI",9,"bold")).pack(anchor="w")
                else:
                    ttk.Label(block,text="Repair estimate unavailable for this component",foreground="#777",wraplength=350).pack(anchor="w")
        if any(issues.get(k) for k in ("mechanical","electrical")):
            ttk.Label(self.components_frame,text="Approximate U.S. repair-shop ranges in USD, not vehicle-specific quotes. Actual costs vary by engine, trim, parts, diagnosis, and labor rate. Complaint reports are not confirmed failures.",wraplength=760,foreground="#666").pack(anchor="w",pady=(3,0))
    @staticmethod
    def categorize(complaints):
        import re
        patterns=(
            ("Airbags / restraints",r"\bair\s*bags?\b|\bairbags?\b|\bseat\s*belt"),
            ("Engine / stalling",r"\bstall|\bengine\b|\bcrank\s*shaft|\bcheck engine"),
            ("Fuel system",r"\bfuel\b|\binjector|\bgasoline"),
            ("Electrical / warning lights",r"\belectrical|\bwarning light|\bindicator light|\bbattery|\balternator"),
            ("Brakes",r"\bbrak"),
            ("Transmission / drivetrain",r"\btransmission|\bgearbox|\bdrivetrain"),
            ("Steering / suspension",r"\bsteer|\bsuspension"),
            ("Fire / overheating",r"\bfire\b|\bburn|\bmelt|\boverheat|\bsmoke"),
        )
        found=[name for name,pattern in patterns if any(re.search(pattern,item,re.I) for item in complaints)]
        return " | ".join(found) if found else ("No categories matched; view original reports" if complaints else "Waiting for reports")
    def toggle_details(self):
        if self.details_visible.get():
            self.facts.pack(fill="x",pady=4)
        else:
            self.facts.pack_forget()
    def refresh_nhtsa(self):
        self.facts.config(state='normal')
        self.facts.delete('1.0','end')
        self.facts.config(state='disabled')
        self.category_label.config(text='Clearing previous results...')
        self.render_component_issues({'mechanical':[],'electrical':[]})
        self.last_facts=None
        if not vehicle_bridge.refresh():
            self.category_label.config(text='Enter a vehicle to refresh complaints.')
        else:
            self.refresh_vehicle()
    def load_vehicle_complaints(self):
        vehicle_bridge.clear_vehicle()
        self.last_facts=None
        self.refresh_vehicle()
        self.lookup_status.config(text="Enter year, make and model, then click Load Vehicle Complaints.")
        self.manual_vehicle()

    def manual_vehicle(self):
        if not vehicle_bridge.set_vehicle(self.year_entry.get(),self.make_entry.get(),self.model_entry.get()):
            messagebox.showwarning("Invalid vehicle","Enter a four-digit year, make and model.")
        else:
            self.refresh_vehicle()
            # Return focus to the popup after the vehicle fields are submitted.
            self.root.after(100,self.root.focus_force)
    def ids(self):
        g=self.groups[self.current]
        return [x for x in [g['primary_id'],g.get('secondary_id'),*(g.get('reserve_ids') or [])] if x]
    def select(self,oid):
        if not self.leave_inline(): return
        self.current=oid;self.index=0;self.show()
    def shift(self,d):
        if self.current and self.leave_inline():
            self.index=(self.index+d)%len(self.ids());self.show()
    def show(self):
        ids=self.ids();r=self.records[ids[self.index]]
        content=self.draft_path(r).read_text(encoding='utf-8-sig')
        self.heading.config(text=f'{self.group_title(self.current)} — {self.translated_title(r["id"])} ({self.index+1}/{len(ids)})')
        self.body.config(state='normal');self.body.delete('1.0','end');self.body.insert('1.0',content);self.body.config(state='disabled')
        self.status.config(text=f'{r["id"]} | DRAFT | Manual preview | Live disabled')
    def leave_inline(self):
        if not self.inline_editing:
            return True
        changed=self.body.get('1.0','end-1c').encode('utf-8')!=self.inline_original
        if changed and not messagebox.askyesno('Discard changes?', 'Unsaved draft changes will be lost. Continue?',parent=self.root):
            return False
        self.inline_editing=False
        self.inline_original=None
        self.inline_record=None
        self.body.config(state='disabled')
        return True
    def edit_inline(self):
        if self.current is None:
            messagebox.showinfo('Select a rebuttal','Select a draft first.',parent=self.root)
            return
        if self.inline_editing:
            self.body.focus_set()
            return
        record=self.records[self.ids()[self.index]]
        path=self.draft_path(record)
        if record['status']!='draft' or (ROOT/'01_Drafts').resolve() not in path.parents or not path.is_file() or path.suffix.lower()!='.txt':
            messagebox.showerror('Protected','Only valid draft text files may be edited.',parent=self.root)
            return
        self.inline_original=path.read_bytes()
        self.inline_record=record
        self.inline_editing=True
        self.body.config(state='normal')
        self.body.focus_set()
        self.status.config(text=record['id']+' | EDITING OFFLINE DRAFT | Click Save Draft to keep changes')
    def save_inline(self):
        if not self.inline_editing:
            messagebox.showinfo('Nothing to save','Click Edit Draft and change the selected rebuttal first.',parent=self.root)
            return
        record=self.inline_record
        path=self.draft_path(record)
        if record['status']!='draft' or (ROOT/'01_Drafts').resolve() not in path.parents or not path.is_file() or path.suffix.lower()!='.txt':
            messagebox.showerror('Protected','Invalid draft file.',parent=self.root)
            return
        content=self.body.get('1.0','end-1c')
        encoded=content.encode('utf-8')
        if not content.strip() or len(encoded)>100000:
            messagebox.showwarning('Invalid draft','Draft must contain text and be under 100 KB.',parent=self.root)
            return
        if path.read_bytes()!=self.inline_original:
            messagebox.showerror('Conflict','Draft changed on disk. Reopen it before saving.',parent=self.root)
            return
        if not messagebox.askyesno('Save Draft','Save to isolated draft library only? This does NOT approve or deploy it.',parent=self.root):
            return
        tmp=None
        try:
            history=ROOT/'04_Archive'/'editor_history'
            history.mkdir(parents=True,exist_ok=True)
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            with (history/(record['id']+'_'+stamp+'.txt')).open('xb') as f:
                f.write(self.inline_original)
            with tempfile.NamedTemporaryFile(mode='wb',dir=path.parent,prefix='.draft-',suffix='.tmp',delete=False) as f:
                tmp=Path(f.name)
                f.write(encoded)
            os.replace(tmp,path)
            self.inline_editing=False
            self.inline_original=None
            self.inline_record=None
            self.show()
        except OSError as exc:
            messagebox.showerror('Save failed',str(exc),parent=self.root)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
    def edit_draft(self):
        if self.current is None:
            messagebox.showinfo('Select a rebuttal', 'Select a draft before editing.', parent=self.root)
            return
        record=self.records[self.ids()[self.index]]
        if record['status']!='draft':
            messagebox.showerror('Protected', 'Only drafts can be edited.', parent=self.root)
            return
        path=self.draft_path(record)
        drafts=(ROOT/'01_Drafts').resolve()
        if drafts not in path.parents or not path.is_file() or path.suffix.lower()!='.txt':
            messagebox.showerror('Invalid path', 'Draft file is outside the draft library.', parent=self.root)
            return
        original=path.read_bytes()
        editor=tk.Toplevel(self.root)
        editor.title('Edit Draft — '+record['id'])
        editor.geometry('720x490')
        editor.transient(self.root)
        editor.grab_set()
        ttk.Label(editor,text=record['id']+' | OFFLINE DRAFT — NOT LIVE',foreground='#a32727').pack(anchor='w',padx=12,pady=8)
        text=tk.Text(editor,wrap='word',undo=True,font=('Segoe UI',12))
        text.pack(fill='both',expand=True,padx=12,pady=6)
        text.insert('1.0',original.decode('utf-8-sig'))
        actions=ttk.Frame(editor)
        actions.pack(fill='x',padx=12,pady=10)
        def save():
            content=text.get('1.0','end-1c')
            if not content.strip():
                messagebox.showwarning('Empty draft', 'A draft cannot be empty.', parent=editor)
                return
            if len(content.encode('utf-8'))>100000:
                messagebox.showwarning('Draft too large', 'Limit is 100 KB.', parent=editor)
                return
            if path.read_bytes()!=original:
                messagebox.showerror('Changed externally', 'Draft changed on disk. Reopen before saving.', parent=editor)
                return
            if not messagebox.askyesno('Save offline draft', 'Save this draft locally? It will NOT be approved or deployed.', parent=editor):
                return
            tmp=None
            try:
                history=ROOT/'04_Archive'/'editor_history'
                history.mkdir(parents=True,exist_ok=True)
                stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                backup=history/(record['id']+'_'+stamp+'.txt')
                with backup.open('xb') as f:
                    f.write(original)
                with tempfile.NamedTemporaryFile(mode='wb',dir=path.parent,prefix='.draft-',suffix='.tmp',delete=False) as f:
                    tmp=Path(f.name)
                    f.write(content.encode('utf-8'))
                os.replace(tmp,path)
                editor.destroy()
                self.show()
            except OSError as exc:
                messagebox.showerror('Save failed',str(exc),parent=editor)
            finally:
                if tmp is not None:
                    tmp.unlink(missing_ok=True)
        ttk.Button(actions,text='Save Draft',command=save).pack(side='left')
        ttk.Button(actions,text='Cancel',command=editor.destroy).pack(side='left',padx=8)
    def clear(self):
        if not self.leave_inline(): return
        self.current=None
        self.heading.config(text='REFUSAL / OPT-OUT — STOP. No rebuttal.')
        self.body.config(state='normal');self.body.delete('1.0','end');self.body.config(state='disabled')
        self.status.config(text='Refusal protection: manual stop/clear; automatic speech detection NOT implemented.')
    @staticmethod
    def keypad_digit(keysym,char):
        # NumLock-on keysyms and NumLock-off navigation keysyms.
        mapping={f'KP_{n}':str(n) for n in range(10)}
        mapping.update({'KP_Insert':'0','KP_End':'1','KP_Down':'2','KP_Next':'3',
                        'KP_Left':'4','KP_Begin':'5','KP_Right':'6','KP_Home':'7',
                        'KP_Up':'8','KP_Prior':'9'})
        return mapping.get(keysym,char)

    def key(self,event):
        # bind_all is filtered to this popup; other application windows are untouched.
        try:
            if event.widget.winfo_toplevel() is not self.root:
                return
        except Exception:
            return
        # Never steal digits while the user is typing vehicle details or text.
        if isinstance(event.widget,(tk.Entry,tk.Text,ttk.Entry,ttk.Combobox,ttk.Spinbox)):
            return
        if event.keysym in ('Left','Right'):
            self.shift(-1 if event.keysym=='Left' else 1)
            return
        digit=self.keypad_digit(event.keysym,event.char)
        return self.activate_digit(digit)

    def activate_digit(self,digit):
        target=self.hotkeys.get(digit)
        if target in self.groups:
            self.select(target)
            return 'break'
        if target in self.records:
            if not self.leave_inline(): return 'break'
            oid=self.records[target]['objection_id']
            if oid in self.groups:
                self.current=oid
                self.index=self.ids().index(target)
                self.show()
                return 'break'
if __name__=='__main__':
    app=tk.Tk()
    from license_runtime import launch
    launch(app, App, lambda msg: messagebox.showerror("License required", msg, parent=app))
