#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sistema POS ROSAN Eventos & Reuniones
Sistema de Inventario, Facturación y Ventas
Compatible con Windows 7+
"""

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
import sqlite3
from datetime import datetime
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib import colors
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'rosan-eventos-2024'

# Configuración de base de datos
DB_PATH = 'database/rosan.db'

def init_db():
    """Inicializar base de datos"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Tabla de productos
    c.execute('''CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE NOT NULL,
        nombre TEXT NOT NULL,
        categoria TEXT NOT NULL,
        precio REAL NOT NULL,
        costo REAL DEFAULT 0,
        stock INTEGER DEFAULT 0,
        descripcion TEXT,
        fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Tabla de clientes
    c.execute('''CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        telefono TEXT,
        email TEXT,
        direccion TEXT,
        fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Tabla de facturas
    c.execute('''CREATE TABLE IF NOT EXISTS facturas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero_factura TEXT UNIQUE NOT NULL,
        cliente_id INTEGER,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        subtotal REAL NOT NULL,
        impuesto REAL DEFAULT 0,
        total REAL NOT NULL,
        metodo_pago TEXT,
        estado TEXT DEFAULT 'completada',
        notas TEXT,
        FOREIGN KEY (cliente_id) REFERENCES clientes(id)
    )''')
    
    # Tabla de detalle de facturas
    c.execute('''CREATE TABLE IF NOT EXISTS detalle_facturas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        factura_id INTEGER NOT NULL,
        producto_id INTEGER NOT NULL,
        cantidad INTEGER NOT NULL,
        precio_unitario REAL NOT NULL,
        subtotal REAL NOT NULL,
        FOREIGN KEY (factura_id) REFERENCES facturas(id),
        FOREIGN KEY (producto_id) REFERENCES productos(id)
    )''')
    
    # Insertar productos de ejemplo si no existen
    c.execute("SELECT COUNT(*) FROM productos")
    if c.fetchone()[0] == 0:
        productos_ejemplo = [
            ('FOTO-4X6', 'Fotografía 4x6', 'Fotografía', 1.50, 0.50, 100, 'Impresión fotográfica tamaño 4x6 pulgadas'),
            ('FOTO-5X7', 'Fotografía 5x7', 'Fotografía', 2.50, 0.80, 100, 'Impresión fotográfica tamaño 5x7 pulgadas'),
            ('FOTO-8X10', 'Fotografía 8x10', 'Fotografía', 5.00, 1.50, 50, 'Impresión fotográfica tamaño 8x10 pulgadas'),
            ('FOTO-CARTA', 'Fotografía Carta', 'Fotografía', 3.50, 1.00, 80, 'Impresión fotográfica tamaño carta'),
            ('SUBL-TAZA', 'Taza Sublimada', 'Sublimación', 8.00, 3.00, 30, 'Taza personalizada con sublimación'),
            ('SUBL-CAMISETA', 'Camiseta Sublimada', 'Sublimación', 15.00, 6.00, 25, 'Camiseta personalizada con sublimación'),
            ('BANNER-1X1', 'Banner 1x1 metro', 'Banner', 12.00, 5.00, 20, 'Banner impreso 1x1 metro'),
            ('BANNER-2X1', 'Banner 2x1 metros', 'Banner', 20.00, 8.00, 15, 'Banner impreso 2x1 metros'),
            ('TARJ-PRES', 'Tarjetas de Presentación (100)', 'Tarjetas', 10.00, 4.00, 50, '100 tarjetas de presentación'),
            ('CUADRO-PVC', 'Cuadro PVC 30x40cm', 'Cuadros', 25.00, 10.00, 15, 'Cuadro impreso en PVC 30x40cm'),
            ('CUADRO-PVC-G', 'Cuadro PVC 50x70cm', 'Cuadros', 45.00, 18.00, 10, 'Cuadro impreso en PVC 50x70cm'),
        ]
        c.executemany('INSERT INTO productos (codigo, nombre, categoria, precio, costo, stock, descripcion) VALUES (?, ?, ?, ?, ?, ?, ?)', productos_ejemplo)
    
    conn.commit()
    conn.close()

def get_db():
    """Obtener conexión a base de datos"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    """Página principal - Dashboard"""
    return render_template('index.html')

@app.route('/pos')
def pos():
    """Punto de Venta"""
    return render_template('pos.html')

@app.route('/inventario')
def inventario():
    """Gestión de Inventario"""
    return render_template('inventario.html')

@app.route('/clientes')
def clientes():
    """Gestión de Clientes"""
    return render_template('clientes.html')

@app.route('/reportes')
def reportes():
    """Reportes"""
    return render_template('reportes.html')

@app.route('/facturas')
def facturas_lista():
    """Lista de Facturas"""
    return render_template('facturas.html')

# API Endpoints

@app.route('/api/productos', methods=['GET'])
def get_productos():
    """Obtener todos los productos"""
    conn = get_db()
    productos = conn.execute('SELECT * FROM productos ORDER BY nombre').fetchall()
    conn.close()
    return jsonify([dict(p) for p in productos])

@app.route('/api/productos/<int:id>', methods=['GET'])
def get_producto(id):
    """Obtener un producto por ID"""
    conn = get_db()
    producto = conn.execute('SELECT * FROM productos WHERE id = ?', (id,)).fetchone()
    conn.close()
    if producto:
        return jsonify(dict(producto))
    return jsonify({'error': 'Producto no encontrado'}), 404

@app.route('/api/productos', methods=['POST'])
def crear_producto():
    """Crear nuevo producto"""
    data = request.json
    try:
        conn = get_db()
        c = conn.cursor()
        c.execute('''INSERT INTO productos (codigo, nombre, categoria, precio, costo, stock, descripcion)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (data['codigo'], data['nombre'], data['categoria'], data['precio'], 
                   data.get('costo', 0), data.get('stock', 0), data.get('descripcion', '')))
        conn.commit()
        producto_id = c.lastrowid
        conn.close()
        return jsonify({'success': True, 'id': producto_id}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'El código de producto ya existe'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/productos/<int:id>', methods=['PUT'])
def actualizar_producto(id):
    """Actualizar producto"""
    data = request.json
    conn = get_db()
    conn.execute('''UPDATE productos SET codigo=?, nombre=?, categoria=?, precio=?, costo=?, stock=?, descripcion=?
                    WHERE id=?''',
                 (data['codigo'], data['nombre'], data['categoria'], data['precio'],
                  data.get('costo', 0), data.get('stock', 0), data.get('descripcion', ''), id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/productos/<int:id>', methods=['DELETE'])
def eliminar_producto(id):
    """Eliminar producto"""
    conn = get_db()
    conn.execute('DELETE FROM productos WHERE id=?', (id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/clientes', methods=['GET'])
def get_clientes():
    """Obtener todos los clientes"""
    conn = get_db()
    clientes = conn.execute('SELECT * FROM clientes ORDER BY nombre').fetchall()
    conn.close()
    return jsonify([dict(c) for c in clientes])

@app.route('/api/clientes', methods=['POST'])
def crear_cliente():
    """Crear nuevo cliente"""
    data = request.json
    conn = get_db()
    c = conn.cursor()
    c.execute('''INSERT INTO clientes (nombre, telefono, email, direccion)
                 VALUES (?, ?, ?, ?)''',
              (data['nombre'], data.get('telefono', ''), data.get('email', ''), data.get('direccion', '')))
    conn.commit()
    cliente_id = c.lastrowid
    conn.close()
    return jsonify({'success': True, 'id': cliente_id}), 201

@app.route('/api/facturas', methods=['POST'])
def crear_factura():
    """Crear nueva factura"""
    data = request.json
    
    try:
        conn = get_db()
        c = conn.cursor()
        
        # Generar número de factura
        fecha = datetime.now()
        numero_factura = f"FAC-{fecha.strftime('%Y%m%d')}-{fecha.strftime('%H%M%S')}"
        
        # Insertar factura
        c.execute('''INSERT INTO facturas (numero_factura, cliente_id, subtotal, impuesto, total, metodo_pago, notas)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (numero_factura, data.get('cliente_id'), data['subtotal'], 
                   data.get('impuesto', 0), data['total'], data['metodo_pago'], data.get('notas', '')))
        
        factura_id = c.lastrowid
        
        # Insertar detalles de factura y actualizar stock
        for item in data['items']:
            c.execute('''INSERT INTO detalle_facturas (factura_id, producto_id, cantidad, precio_unitario, subtotal)
                         VALUES (?, ?, ?, ?, ?)''',
                      (factura_id, item['producto_id'], item['cantidad'], item['precio_unitario'], item['subtotal']))
            
            # Actualizar stock
            c.execute('UPDATE productos SET stock = stock - ? WHERE id = ?',
                      (item['cantidad'], item['producto_id']))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'factura_id': factura_id, 'numero_factura': numero_factura}), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/facturas', methods=['GET'])
def get_facturas():
    """Obtener todas las facturas"""
    conn = get_db()
    facturas = conn.execute('''SELECT f.*, c.nombre as cliente_nombre 
                               FROM facturas f 
                               LEFT JOIN clientes c ON f.cliente_id = c.id 
                               ORDER BY f.fecha DESC LIMIT 100''').fetchall()
    conn.close()
    return jsonify([dict(f) for f in facturas])

@app.route('/api/facturas/<int:id>', methods=['GET'])
def get_factura(id):
    """Obtener detalle de una factura"""
    conn = get_db()
    factura = conn.execute('''SELECT f.*, c.nombre as cliente_nombre, c.telefono, c.direccion
                              FROM facturas f 
                              LEFT JOIN clientes c ON f.cliente_id = c.id 
                              WHERE f.id = ?''', (id,)).fetchone()
    
    if not factura:
        conn.close()
        return jsonify({'error': 'Factura no encontrada'}), 404
    
    detalles = conn.execute('''SELECT d.*, p.nombre as producto_nombre, p.codigo
                               FROM detalle_facturas d
                               JOIN productos p ON d.producto_id = p.id
                               WHERE d.factura_id = ?''', (id,)).fetchall()
    conn.close()
    
    return jsonify({
        'factura': dict(factura),
        'detalles': [dict(d) for d in detalles]
    })

@app.route('/api/facturas/<int:id>/pdf', methods=['GET'])
def generar_pdf_factura(id):
    """Generar PDF de factura"""
    conn = get_db()
    factura = conn.execute('''SELECT f.*, c.nombre as cliente_nombre, c.telefono, c.direccion
                              FROM facturas f 
                              LEFT JOIN clientes c ON f.cliente_id = c.id 
                              WHERE f.id = ?''', (id,)).fetchone()
    
    if not factura:
        conn.close()
        return jsonify({'error': 'Factura no encontrada'}), 404
    
    detalles = conn.execute('''SELECT d.*, p.nombre as producto_nombre, p.codigo
                               FROM detalle_facturas d
                               JOIN productos p ON d.producto_id = p.id
                               WHERE d.factura_id = ?''', (id,)).fetchall()
    conn.close()
    
    # Crear PDF
    filename = f"reports/factura_{factura['numero_factura']}.pdf"
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter
    
    # Encabezado
    c.setFont("Helvetica-Bold", 20)
    c.drawString(1*inch, height - 1*inch, "ROSAN Eventos & Reuniones")
    
    c.setFont("Helvetica", 10)
    c.drawString(1*inch, height - 1.3*inch, "Sublimación • Impresión • Banner • Tarjetas")
    c.drawString(1*inch, height - 1.5*inch, "Cuadros PVC • Fotografías")
    
    # Número de factura
    c.setFont("Helvetica-Bold", 14)
    c.drawString(1*inch, height - 2*inch, f"FACTURA: {factura['numero_factura']}")
    
    c.setFont("Helvetica", 10)
    fecha = datetime.strptime(factura['fecha'], '%Y-%m-%d %H:%M:%S')
    c.drawString(1*inch, height - 2.3*inch, f"Fecha: {fecha.strftime('%d/%m/%Y %H:%M')}")
    
    # Cliente
    if factura['cliente_nombre']:
        c.drawString(1*inch, height - 2.7*inch, f"Cliente: {factura['cliente_nombre']}")
        if factura['telefono']:
            c.drawString(1*inch, height - 2.9*inch, f"Teléfono: {factura['telefono']}")
    
    # Tabla de productos
    y = height - 3.5*inch
    c.setFont("Helvetica-Bold", 10)
    c.drawString(1*inch, y, "Cant.")
    c.drawString(1.5*inch, y, "Código")
    c.drawString(2.5*inch, y, "Descripción")
    c.drawString(5*inch, y, "P.Unit")
    c.drawString(6*inch, y, "Subtotal")
    
    c.line(1*inch, y - 0.1*inch, 6.5*inch, y - 0.1*inch)
    
    y -= 0.3*inch
    c.setFont("Helvetica", 9)
    
    for detalle in detalles:
        c.drawString(1*inch, y, str(detalle['cantidad']))
        c.drawString(1.5*inch, y, detalle['codigo'])
        
        # Truncar descripción si es muy larga
        nombre = detalle['producto_nombre']
        if len(nombre) > 40:
            nombre = nombre[:37] + "..."
        c.drawString(2.5*inch, y, nombre)
        
        c.drawRightString(5.5*inch, y, f"${detalle['precio_unitario']:.2f}")
        c.drawRightString(6.5*inch, y, f"${detalle['subtotal']:.2f}")
        y -= 0.25*inch
    
    # Totales
    y -= 0.3*inch
    c.line(4.5*inch, y, 6.5*inch, y)
    y -= 0.25*inch
    
    c.setFont("Helvetica-Bold", 10)
    c.drawString(4.5*inch, y, "Subtotal:")
    c.drawRightString(6.5*inch, y, f"${factura['subtotal']:.2f}")
    
    if factura['impuesto'] > 0:
        y -= 0.25*inch
        c.drawString(4.5*inch, y, "Impuesto:")
        c.drawRightString(6.5*inch, y, f"${factura['impuesto']:.2f}")
    
    y -= 0.25*inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4.5*inch, y, "TOTAL:")
    c.drawRightString(6.5*inch, y, f"${factura['total']:.2f}")
    
    # Método de pago
    y -= 0.4*inch
    c.setFont("Helvetica", 10)
    c.drawString(1*inch, y, f"Método de pago: {factura['metodo_pago']}")
    
    # Notas
    if factura['notas']:
        y -= 0.4*inch
        c.drawString(1*inch, y, "Notas:")
        y -= 0.2*inch
        c.setFont("Helvetica", 9)
        c.drawString(1*inch, y, factura['notas'][:100])
    
    # Pie de página
    c.setFont("Helvetica-Oblique", 8)
    c.drawCentredString(width/2, 1*inch, "Gracias por su preferencia")
    c.drawCentredString(width/2, 0.7*inch, "ROSAN Eventos & Reuniones")
    
    c.save()
    
    return send_file(filename, as_attachment=True)

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """Obtener estadísticas del dashboard"""
    conn = get_db()
    
    # Ventas del día
    hoy = datetime.now().strftime('%Y-%m-%d')
    ventas_hoy = conn.execute('''SELECT COUNT(*) as total_facturas, COALESCE(SUM(total), 0) as total_ventas
                                 FROM facturas WHERE DATE(fecha) = ?''', (hoy,)).fetchone()
    
    # Productos con stock bajo
    stock_bajo = conn.execute('''SELECT COUNT(*) FROM productos WHERE stock < 10''').fetchone()[0]
    
    # Total clientes
    total_clientes = conn.execute('''SELECT COUNT(*) FROM clientes''').fetchone()[0]
    
    # Ventas últimos 7 días
    ventas_semana = conn.execute('''SELECT DATE(fecha) as fecha, COUNT(*) as facturas, SUM(total) as total
                                    FROM facturas 
                                    WHERE fecha >= date('now', '-7 days')
                                    GROUP BY DATE(fecha)
                                    ORDER BY fecha''').fetchall()
    
    # Productos más vendidos
    top_productos = conn.execute('''SELECT p.nombre, SUM(d.cantidad) as total_vendido
                                    FROM detalle_facturas d
                                    JOIN productos p ON d.producto_id = p.id
                                    JOIN facturas f ON d.factura_id = f.id
                                    WHERE f.fecha >= date('now', '-30 days')
                                    GROUP BY p.id
                                    ORDER BY total_vendido DESC
                                    LIMIT 5''').fetchall()
    
    conn.close()
    
    return jsonify({
        'ventas_hoy': dict(ventas_hoy),
        'stock_bajo': stock_bajo,
        'total_clientes': total_clientes,
        'ventas_semana': [dict(v) for v in ventas_semana],
        'top_productos': [dict(p) for p in top_productos]
    })

if __name__ == '__main__':
    # Crear directorio de base de datos si no existe
    os.makedirs('database', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    
    # Inicializar base de datos
    init_db()
    
    # Ejecutar aplicación
    print("="*60)
    print("Sistema POS ROSAN Eventos & Reuniones")
    print("="*60)
    print("Iniciando servidor...")
    print("Accede al sistema en: http://localhost:5000")
    print("Presiona Ctrl+C para detener el servidor")
    print("="*60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
