import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE=Path(__file__).resolve().parent
DB=BASE/'inventory.db'
class InventoryApp:
    def __init__(self,root):
        self.root=root;root.title('Inventory & Billing System');root.geometry('1050x650')
        self.db=sqlite3.connect(DB)
        self.db.execute('CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, price TEXT NOT NULL, stock INTEGER NOT NULL CHECK(stock>=0))')
        self.db.execute('CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY, date TEXT, customer TEXT, total TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS items(sale_id INTEGER, product TEXT, qty INTEGER, price TEXT, amount TEXT)')
        self.db.commit();self.cart={}
        tabs=ttk.Notebook(root);tabs.pack(fill='both',expand=True,padx=12,pady=12)
        self.inventory=ttk.Frame(tabs);self.billing=ttk.Frame(tabs);self.history=ttk.Frame(tabs)
        for frame,label in [(self.inventory,'Inventory'),(self.billing,'Billing'),(self.history,'Sales History')]:tabs.add(frame,text=label)
        self.build_inventory();self.build_billing();self.build_history();self.refresh()
        root.protocol('WM_DELETE_WINDOW',self.close)
    def table(self,parent,cols):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True,padx=10,pady=10)
        tree=ttk.Treeview(frame,columns=cols,show='headings')
        for col in cols:tree.heading(col,text=col);tree.column(col,width=140)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=tree.yview);tree.configure(yscrollcommand=scroll.set)
        tree.pack(side='left',fill='both',expand=True);scroll.pack(side='right',fill='y');return tree
    def build_inventory(self):
        form=ttk.Frame(self.inventory);form.pack(fill='x',padx=10,pady=12)
        self.name=tk.StringVar();self.price=tk.StringVar();self.stock=tk.StringVar()
        for i,(label,var) in enumerate([('Product',self.name),('Price INR',self.price),('Stock',self.stock)]):
            ttk.Label(form,text=label).grid(row=0,column=i*2,padx=5)
            ttk.Entry(form,textvariable=var,width=19).grid(row=0,column=i*2+1,padx=5)
        buttons=ttk.Frame(self.inventory);buttons.pack(fill='x',padx=10)
        for label,fn in [('Add',self.add),('Update selected',self.update),('Delete selected',self.delete),('Clear',self.clear)]:ttk.Button(buttons,text=label,command=fn).pack(side='left',padx=4)
        self.search=tk.StringVar();ttk.Label(buttons,text='Search').pack(side='left',padx=12)
        ttk.Entry(buttons,textvariable=self.search).pack(side='left');self.search.trace_add('write',lambda *_:self.refresh_products())
        self.products=self.table(self.inventory,('ID','Product','Price INR','Stock'));self.products.bind('<<TreeviewSelect>>',self.pick)
        self.low=ttk.Label(self.inventory,text='');self.low.pack(anchor='w',padx=15)
    def build_billing(self):
        top=ttk.Frame(self.billing);top.pack(fill='x',padx=10,pady=12)
        self.customer=tk.StringVar(value='Walk-in Customer');self.quantity=tk.StringVar(value='1');self.discount=tk.StringVar(value='0');self.tax=tk.StringVar(value='0')
        for i,(label,var) in enumerate([('Customer',self.customer),('Qty',self.quantity),('Discount INR',self.discount),('Tax %',self.tax)]):
            ttk.Label(top,text=label).grid(row=0,column=2*i,padx=4);ttk.Entry(top,textvariable=var,width=16).grid(row=0,column=2*i+1,padx=4)
        row=ttk.Frame(self.billing);row.pack(fill='x',padx=10)
        self.choices=ttk.Combobox(row,state='readonly',width=48);self.choices.pack(side='left',padx=4)
        for label,fn in [('Add to cart',self.add_cart),('Remove item',self.remove_cart),('Clear cart',self.clear_cart)]:ttk.Button(row,text=label,command=fn).pack(side='left',padx=4)
        self.cart_tree=self.table(self.billing,('ID','Product','Qty','Price','Amount'))
        foot=ttk.Frame(self.billing);foot.pack(fill='x',padx=10,pady=10)
        self.total_label=ttk.Label(foot,text='Total: INR 0.00',font=('Arial',12,'bold'));self.total_label.pack(side='left')
        ttk.Button(foot,text='Save Bill / Invoice',command=self.checkout).pack(side='right')
        self.discount.trace_add('write',lambda *_:self.refresh_cart());self.tax.trace_add('write',lambda *_:self.refresh_cart())
    def build_history(self):
        row=ttk.Frame(self.history);row.pack(fill='x',padx=10,pady=10)
        ttk.Button(row,text='Refresh',command=self.refresh_sales).pack(side='left',padx=4)
        ttk.Button(row,text='Export CSV',command=self.export).pack(side='left',padx=4)
        ttk.Button(row,text='View invoice',command=self.view_invoice).pack(side='left',padx=4)
        self.summary=ttk.Label(self.history,text='');self.summary.pack(anchor='w',padx=15)
        self.sales=self.table(self.history,('Bill ID','Date','Customer','Total INR'))
    def selected(self):
        selection=self.products.selection()
        if not selection:raise ValueError('Select a product first')
        return int(self.products.item(selection[0],'values')[0])
    def values(self):
        name=self.name.get().strip()
        if not name:raise ValueError('Enter a product name')
        price=Decimal(self.price.get()).quantize(Decimal('0.01'));stock=int(self.stock.get())
        if not price.is_finite() or price<0 or stock<0:raise ValueError('Price and stock cannot be negative')
        return name,str(price),stock
    def add(self):
        try:
            with self.db:self.db.execute('INSERT INTO products(name,price,stock) VALUES(?,?,?)',self.values())
            self.clear();self.refresh()
        except (ValueError,InvalidOperation,sqlite3.Error) as e:messagebox.showerror('Product error',str(e))
    def update(self):
        try:
            pid=self.selected();v=self.values()
            with self.db:self.db.execute('UPDATE products SET name=?,price=?,stock=? WHERE id=?',(*v,pid))
            self.clear();self.refresh()
        except (ValueError,InvalidOperation,sqlite3.Error) as e:messagebox.showerror('Product error',str(e))
    def delete(self):
        try:pid=self.selected()
        except ValueError as e:messagebox.showwarning('Selection',str(e));return
        if messagebox.askyesno('Delete','Delete selected product?'):
            with self.db:self.db.execute('DELETE FROM products WHERE id=?',(pid,))
            self.cart.pop(pid,None);self.clear();self.refresh()
    def clear(self):
        for v in (self.name,self.price,self.stock):v.set('')
    def pick(self,event=None):
        try:
            pid=self.selected();row=self.db.execute('SELECT name,price,stock FROM products WHERE id=?',(pid,)).fetchone()
            if row:
                for var,value in zip((self.name,self.price,self.stock),row):var.set(str(value))
        except ValueError:pass
    def refresh_products(self):
        self.rows=self.db.execute('SELECT id,name,price,stock FROM products ORDER BY name').fetchall()
        for item in self.products.get_children():self.products.delete(item)
        for row in self.rows:
            if self.search.get().lower() in row[1].lower():self.products.insert('','end',values=row)
        self.choices['values']=[f'{r[0]} | {r[1]} | INR {r[2]} | Stock {r[3]}' for r in self.rows]
        if self.rows:self.choices.current(0)
        else:self.choices.set('')
        self.low.config(text=f'Low stock (5 or fewer): {sum(r[3]<=5 for r in self.rows)} products')
    def add_cart(self):
        try:
            index=self.choices.current()
            if index<0:raise ValueError('Add a product first')
            pid,name,price,stock=self.rows[index];qty=int(self.quantity.get())
            if qty<=0 or qty+self.cart.get(pid,0)>stock:raise ValueError(f'Invalid quantity. Available stock: {stock}')
            self.cart[pid]=self.cart.get(pid,0)+qty;self.refresh_cart()
        except ValueError as e:messagebox.showerror('Cart',str(e))
    def remove_cart(self):
        sel=self.cart_tree.selection()
        if sel:self.cart.pop(int(self.cart_tree.item(sel[0],'values')[0]),None);self.refresh_cart()
    def clear_cart(self):self.cart.clear();self.refresh_cart()
    def calculate(self):
        discount=Decimal(self.discount.get());tax_rate=Decimal(self.tax.get())
        if not discount.is_finite() or not tax_rate.is_finite() or discount<0 or not 0<=tax_rate<=100:raise ValueError('Enter a valid discount and tax percentage (0-100)')
        lookup={r[0]:r for r in self.db.execute('SELECT id,name,price,stock FROM products')}
        items=[];subtotal=Decimal('0.00')
        for pid,qty in self.cart.items():
            if pid not in lookup or qty>lookup[pid][3]:raise ValueError('A cart item is unavailable or out of stock')
            _,name,price,_=lookup[pid];amount=Decimal(price)*qty;subtotal+=amount
            items.append((pid,name,qty,price,str(amount.quantize(Decimal('0.01')))))
        if discount>subtotal:raise ValueError('Discount exceeds subtotal')
        tax=((subtotal-discount)*tax_rate/100).quantize(Decimal('0.01'))
        total=(subtotal-discount+tax).quantize(Decimal('0.01'))
        return items,subtotal,discount,tax,total
    def refresh_cart(self):
        for item in self.cart_tree.get_children():self.cart_tree.delete(item)
        try:
            items,sub,disc,tax,total=self.calculate()
            for item in items:self.cart_tree.insert('','end',values=item)
            self.total_label.config(text=f'Subtotal INR {sub:.2f} | Discount {disc:.2f} | Tax {tax:.2f} | Total INR {total:.2f}')
        except (ValueError,InvalidOperation) as e:self.total_label.config(text=f'Check bill values: {e}')
    def checkout(self):
        try:
            if not self.cart:raise ValueError('Cart is empty')
            items,sub,disc,tax,total=self.calculate();customer=self.customer.get().strip() or 'Walk-in Customer'
            with self.db:
                cursor=self.db.execute('INSERT INTO sales(date,customer,total) VALUES(?,?,?)',(datetime.now().strftime('%Y-%m-%d %H:%M:%S'),customer,str(total)))
                bill=cursor.lastrowid
                for pid,name,qty,price,amount in items:
                    cur=self.db.execute('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?',(qty,pid,qty))
                    if cur.rowcount!=1:raise ValueError('Stock changed; cannot complete bill')
                    self.db.execute('INSERT INTO items(sale_id,product,qty,price,amount) VALUES(?,?,?,?,?)',(bill,name,qty,price,amount))
            path=self.invoice(bill,sub,disc,tax)
            self.cart.clear();self.refresh();messagebox.showinfo('Success',f'Bill #{bill} saved. Invoice: {path}')
        except (ValueError,InvalidOperation,sqlite3.Error,OSError) as e:messagebox.showerror('Billing error',str(e))
    def invoice(self,bill,sub=None,disc=None,tax=None):
        row=self.db.execute('SELECT date,customer,total FROM sales WHERE id=?',(bill,)).fetchone()
        if not row:raise ValueError('Bill not found')
        items=self.db.execute('SELECT product,qty,price,amount FROM items WHERE sale_id=?',(bill,)).fetchall()
        lines=['INVENTORY & BILLING SYSTEM',f'Bill: {bill}',f'Date: {row[0]}',f'Customer: {row[1]}','-'*45]
        for name,qty,price,amount in items:lines.append(f'{name} | {qty} x INR {price} = INR {amount}')
        if sub is not None:lines.extend([f'Subtotal: INR {sub:.2f}',f'Discount: INR {disc:.2f}',f'Tax: INR {tax:.2f}'])
        lines.append(f'TOTAL: INR {row[2]}');lines.append('Thank you!')
        folder=BASE/'invoices';folder.mkdir(exist_ok=True);path=folder/f'invoice_{bill}.txt';path.write_text('\n'.join(lines)+'\n',encoding='utf-8');return path
    def view_invoice(self):
        sel=self.sales.selection()
        if not sel:messagebox.showwarning('Selection','Select a bill');return
        bill=int(self.sales.item(sel[0],'values')[0]);path=self.invoice(bill)
        window=tk.Toplevel(self.root);window.title(f'Invoice {bill}');window.geometry('600x450')
        text=tk.Text(window);text.pack(fill='both',expand=True);text.insert('1.0',path.read_text(encoding='utf-8'));text.config(state='disabled')
    def refresh_sales(self):
        rows=self.db.execute('SELECT id,date,customer,total FROM sales ORDER BY id DESC').fetchall()
        for item in self.sales.get_children():self.sales.delete(item)
        for row in rows:self.sales.insert('','end',values=row)
        today=datetime.now().strftime('%Y-%m-%d');month=today[:7]
        daily=sum((Decimal(r[3]) for r in rows if r[1].startswith(today)),Decimal('0'))
        monthly=sum((Decimal(r[3]) for r in rows if r[1].startswith(month)),Decimal('0'))
        self.summary.config(text=f'Total bills: {len(rows)} | Today: INR {daily:.2f} | This month: INR {monthly:.2f}')
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                w=csv.writer(f);w.writerow(['Bill ID','Date','Customer','Total INR']);w.writerows(self.db.execute('SELECT id,date,customer,total FROM sales'))
            messagebox.showinfo('Export','Sales CSV exported')
        except OSError as e:messagebox.showerror('Export error',str(e))
    def refresh(self):self.refresh_products();self.refresh_cart();self.refresh_sales()
    def close(self):self.db.close();self.root.destroy()
if __name__=='__main__':
    root=tk.Tk();InventoryApp(root);root.mainloop()
