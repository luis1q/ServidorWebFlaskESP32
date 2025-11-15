from flask import Flask, render_template_string, jsonify, request
import requests
from datetime import datetime
import json
import os

app = Flask(__name__)

# ⭐ CAMBIA ESTA IP
ESP32_IP = "10.20.193.222"

# Historial en memoria con límite
MAX_HISTORICO = 50
historial = []

# Estadísticas
estadisticas = {
    'temp_min': float('inf'),
    'temp_max': float('-inf'),
    'hum_min': float('inf'),
    'hum_max': float('-inf'),
    'total_lecturas': 0,
    'errores': 0
}

HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard ESP32 - DHT11</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { 
            margin: 0; 
            padding: 0; 
            box-sizing: border-box; 
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container { 
            max-width: 1400px; 
            margin: 0 auto; 
        }
        
        header {
            text-align: center;
            margin-bottom: 30px;
        }
        
        h1 { 
            color: white; 
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
            margin-bottom: 10px;
        }
        
        .info-ip {
            color: rgba(255,255,255,0.9);
            font-size: 1.1em;
            background: rgba(0,0,0,0.2);
            display: inline-block;
            padding: 8px 20px;
            border-radius: 20px;
        }
        
        .status {
            background: rgba(255,255,255,0.2);
            backdrop-filter: blur(10px);
            color: white;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            margin-bottom: 20px;
            font-size: 1.1em;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }
        
        .status.ok { 
            background: rgba(76, 175, 80, 0.4); 
        }
        
        .status.error { 
            background: rgba(244, 67, 54, 0.4); 
        }
        
        .status.cargando {
            background: rgba(255, 193, 7, 0.4);
        }
        
        .spinner {
            border: 3px solid rgba(255,255,255,0.3);
            border-top: 3px solid white;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .card {
            background: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            transition: transform 0.3s ease;
        }
        
        .card:hover {
            transform: translateY(-5px);
        }
        
        .card-icon {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .card-titulo { 
            font-size: 0.9em; 
            color: #666; 
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .card-valor { 
            font-size: 2.5em; 
            font-weight: bold; 
            color: #667eea;
            line-height: 1;
        }
        
        .card-unidad { 
            font-size: 1.2em; 
            color: #999;
            margin-left: 5px;
        }
        
        .card-rango {
            font-size: 0.85em;
            color: #999;
            margin-top: 10px;
            padding-top: 10px;
            border-top: 1px solid #eee;
        }
        
        .grafico {
            background: white;
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 20px;
        }
        
        .grafico h3 {
            margin-bottom: 20px;
            color: #333;
        }
        
        .controles {
            background: rgba(255,255,255,0.2);
            backdrop-filter: blur(10px);
            padding: 20px;
            border-radius: 15px;
            margin-bottom: 20px;
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            align-items: center;
        }
        
        .btn {
            background: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1em;
            font-weight: 600;
            color: #667eea;
            transition: all 0.3s ease;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgba(0,0,0,0.2);
        }
        
        .btn:active {
            transform: translateY(0);
        }
        
        .btn-danger {
            background: #f44336;
            color: white;
        }
        
        .intervalo-selector {
            display: flex;
            align-items: center;
            gap: 10px;
            color: white;
        }
        
        select {
            padding: 10px;
            border-radius: 8px;
            border: none;
            font-size: 1em;
            cursor: pointer;
        }
        
        footer {
            text-align: center;
            color: rgba(255,255,255,0.8);
            margin-top: 30px;
            padding: 20px;
        }
        
        @media (max-width: 768px) {
            h1 { font-size: 2em; }
            .card-valor { font-size: 2em; }
            .grid { grid-template-columns: 1fr 1fr; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🌡️ Dashboard ESP32 - DHT11</h1>
            <div class="info-ip">📡 ESP32: {{ esp32_ip }}</div>
        </header>
        
        <div id="status" class="status cargando">
            <div class="spinner"></div>
            <span>Conectando con ESP32...</span>
        </div>
        
        <div class="controles">
            <button class="btn" onclick="actualizar()">🔄 Actualizar Ahora</button>
            <button class="btn btn-danger" onclick="limpiarHistorial()">🗑️ Limpiar Histórico</button>
            <div class="intervalo-selector">
                <label>Intervalo de actualización:</label>
                <select id="intervalo" onchange="cambiarIntervalo()">
                    <option value="1000">1 segundo</option>
                    <option value="2000">2 segundos</option>
                    <option value="3000" selected>3 segundos</option>
                    <option value="5000">5 segundos</option>
                    <option value="10000">10 segundos</option>
                </select>
            </div>
        </div>
        
        <div class="grid">
            <div class="card">
                <div class="card-icon">🌡️</div>
                <div class="card-titulo">Temperatura</div>
                <div>
                    <span class="card-valor" id="temp">--</span>
                    <span class="card-unidad">°C</span>
                </div>
                <div class="card-rango" id="temp-rango">Min: -- | Max: --</div>
            </div>
            
            <div class="card">
                <div class="card-icon">💧</div>
                <div class="card-titulo">Humedad</div>
                <div>
                    <span class="card-valor" id="hum">--</span>
                    <span class="card-unidad">%</span>
                </div>
                <div class="card-rango" id="hum-rango">Min: -- | Max: --</div>
            </div>
            
            <div class="card">
                <div class="card-icon">📊</div>
                <div class="card-titulo">Lecturas Totales</div>
                <div>
                    <span class="card-valor" id="lecturas">0</span>
                </div>
            </div>
            
            <div class="card">
                <div class="card-icon">⏱️</div>
                <div class="card-titulo">Última Actualización</div>
                <div>
                    <span class="card-valor" id="ultima-hora" style="font-size:1.5em;">--:--:--</span>
                </div>
            </div>
        </div>
        
        <div class="grafico">
            <h3>📈 Histórico de Lecturas</h3>
            <canvas id="chart"></canvas>
        </div>
        
        <footer>
            <p>Dashboard creado con Flask + ESP32 + DHT11</p>
            <p>Desarrollado con ❤️</p>
        </footer>
    </div>

    <script>
        let intervaloActualizacion = null;
        let tiempoIntervalo = 3000;
        
        const ctx = document.getElementById('chart').getContext('2d');
        const chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Temperatura (°C)',
                        data: [],
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4,
                        fill: true,
                        yAxisID: 'y',
                        pointRadius: 4,
                        pointHoverRadius: 6
                    },
                    {
                        label: 'Humedad (%)',
                        data: [],
                        borderColor: '#764ba2',
                        backgroundColor: 'rgba(118, 75, 162, 0.1)',
                        tension: 0.4,
                        fill: true,
                        yAxisID: 'y1',
                        pointRadius: 4,
                        pointHoverRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0,0,0,0.8)',
                        padding: 12,
                        titleFont: { size: 14 },
                        bodyFont: { size: 13 }
                    }
                },
                scales: {
                    y: { 
                        type: 'linear', 
                        position: 'left',
                        title: { 
                            display: true, 
                            text: 'Temperatura °C',
                            font: { size: 14, weight: 'bold' }
                        },
                        grid: { color: 'rgba(0,0,0,0.05)' }
                    },
                    y1: { 
                        type: 'linear', 
                        position: 'right',
                        title: { 
                            display: true, 
                            text: 'Humedad %',
                            font: { size: 14, weight: 'bold' }
                        },
                        grid: { drawOnChartArea: false },
                        min: 0,
                        max: 100
                    },
                    x: {
                        grid: { color: 'rgba(0,0,0,0.05)' }
                    }
                }
            }
        });

        async function actualizar() {
            try {
                const res = await fetch('/api/datos');
                const data = await res.json();
                
                if (data.error) {
                    throw new Error(data.error);
                }
                
                // Actualizar valores
                document.getElementById('temp').textContent = data.temperatura.toFixed(1);
                document.getElementById('hum').textContent = data.humedad.toFixed(1);
                document.getElementById('ultima-hora').textContent = data.hora;
                
                // Actualizar estado
                document.getElementById('status').innerHTML = 
                    '✅ <span>Conectado y activo</span>';
                document.getElementById('status').className = 'status ok';
                
                // Actualizar estadísticas y gráfico
                await actualizarEstadisticas();
                await actualizarGrafico();
                
            } catch (err) {
                console.error('Error:', err);
                document.getElementById('status').innerHTML = 
                    `❌ <span>Error: ${err.message}</span>`;
                document.getElementById('status').className = 'status error';
            }
        }

        async function actualizarEstadisticas() {
            try {
                const res = await fetch('/api/estadisticas');
                const data = await res.json();
                
                document.getElementById('lecturas').textContent = data.total_lecturas;
                document.getElementById('temp-rango').textContent = 
                    `Min: ${data.temp_min}°C | Max: ${data.temp_max}°C`;
                document.getElementById('hum-rango').textContent = 
                    `Min: ${data.hum_min}% | Max: ${data.hum_max}%`;
                
            } catch (err) {
                console.error('Error al obtener estadísticas:', err);
            }
        }

        async function actualizarGrafico() {
            try {
                const res = await fetch('/api/historial');
                const data = await res.json();
                
                chart.data.labels = data.horas;
                chart.data.datasets[0].data = data.temperaturas;
                chart.data.datasets[1].data = data.humedades;
                chart.update('none');
                
            } catch (err) {
                console.error('Error al actualizar gráfico:', err);
            }
        }

        async function limpiarHistorial() {
            if (!confirm('¿Estás seguro de que quieres limpiar el histórico?')) {
                return;
            }
            
            try {
                const res = await fetch('/api/limpiar', { method: 'POST' });
                const data = await res.json();
                
                if (data.success) {
                    alert('✅ Histórico limpiado correctamente');
                    await actualizarGrafico();
                    await actualizarEstadisticas();
                }
            } catch (err) {
                alert('❌ Error al limpiar el histórico: ' + err.message);
            }
        }

        function cambiarIntervalo() {
            const select = document.getElementById('intervalo');
            tiempoIntervalo = parseInt(select.value);
            
            if (intervaloActualizacion) {
                clearInterval(intervaloActualizacion);
            }
            
            intervaloActualizacion = setInterval(actualizar, tiempoIntervalo);
            console.log(`Intervalo cambiado a ${tiempoIntervalo}ms`);
        }

        // Iniciar
        actualizar();
        intervaloActualizacion = setInterval(actualizar, tiempoIntervalo);
        
        // Limpiar al cerrar
        window.addEventListener('beforeunload', () => {
            if (intervaloActualizacion) {
                clearInterval(intervaloActualizacion);
            }
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML, esp32_ip=ESP32_IP)

@app.route('/api/datos')
def datos():
    """Obtiene datos actuales del ESP32"""
    try:
        url = f"http://{ESP32_IP}/datos"
        print(f"🔍 Intentando conectar a: {url}")
        res = requests.get(url, timeout=5)
        
        print(f"✅ Respuesta recibida: {res.status_code}")
        
        if res.status_code != 200:
            estadisticas['errores'] += 1
            print(f"❌ Código de error: {res.status_code}")
            return jsonify({
                'error': f'ESP32 respondió con código {res.status_code}'
            }), 500
        
        datos = res.json()
        print(f"📊 Datos recibidos: {datos}")
        
        # Validar datos
        if not isinstance(datos.get('temperatura'), (int, float)) or \
           not isinstance(datos.get('humedad'), (int, float)):
            return jsonify({'error': 'Datos inválidos del sensor'}), 500
        
        # Agregar hora
        hora = datetime.now().strftime('%H:%M:%S')
        datos['hora'] = hora
        
        # Actualizar estadísticas
        temp = datos['temperatura']
        hum = datos['humedad']
        
        estadisticas['temp_min'] = min(estadisticas['temp_min'], temp)
        estadisticas['temp_max'] = max(estadisticas['temp_max'], temp)
        estadisticas['hum_min'] = min(estadisticas['hum_min'], hum)
        estadisticas['hum_max'] = max(estadisticas['hum_max'], hum)
        estadisticas['total_lecturas'] += 1
        
        # Guardar en historial
        historial.append({
            'temperatura': temp,
            'humedad': hum,
            'hora': hora,
            'timestamp': datetime.now().isoformat()
        })
        
        # Mantener solo últimas N lecturas
        if len(historial) > MAX_HISTORICO:
            historial.pop(0)
        
        return jsonify(datos)
        
    except requests.exceptions.Timeout:
        estadisticas['errores'] += 1
        print(f"⏱️ TIMEOUT al conectar con {ESP32_IP}")
        return jsonify({
            'error': 'Timeout - ESP32 no responde a tiempo'
        }), 500
        
    except requests.exceptions.ConnectionError as e:
        estadisticas['errores'] += 1
        print(f"🔌 ERROR DE CONEXIÓN: {str(e)}")
        return jsonify({
            'error': f'No se puede conectar a {ESP32_IP}. Verifica que el ESP32 esté encendido y en la misma red'
        }), 500
        
    except json.JSONDecodeError as e:
        estadisticas['errores'] += 1
        print(f"📋 ERROR JSON: {str(e)}")
        return jsonify({
            'error': 'Respuesta inválida del ESP32 (no es JSON válido)'
        }), 500
        
    except Exception as e:
        estadisticas['errores'] += 1
        print(f"❌ ERROR INESPERADO: {type(e).__name__}: {str(e)}")
        return jsonify({
            'error': f'Error inesperado: {str(e)}'
        }), 500

@app.route('/api/historial')
def obtener_historial():
    """Devuelve el histórico de datos"""
    return jsonify({
        'temperaturas': [d['temperatura'] for d in historial],
        'humedades': [d['humedad'] for d in historial],
        'horas': [d['hora'] for d in historial],
        'total': len(historial)
    })

@app.route('/api/estadisticas')
def obtener_estadisticas():
    """Devuelve estadísticas acumuladas"""
    return jsonify({
        'temp_min': round(estadisticas['temp_min'], 1) if estadisticas['temp_min'] != float('inf') else 0,
        'temp_max': round(estadisticas['temp_max'], 1) if estadisticas['temp_max'] != float('-inf') else 0,
        'hum_min': round(estadisticas['hum_min'], 1) if estadisticas['hum_min'] != float('inf') else 0,
        'hum_max': round(estadisticas['hum_max'], 1) if estadisticas['hum_max'] != float('-inf') else 0,
        'total_lecturas': estadisticas['total_lecturas'],
        'errores': estadisticas['errores'],
        'datos_historico': len(historial)
    })

@app.route('/api/limpiar', methods=['POST'])
def limpiar_historial():
    """Limpia el histórico y resetea estadísticas"""
    historial.clear()
    estadisticas.update({
        'temp_min': float('inf'),
        'temp_max': float('-inf'),
        'hum_min': float('inf'),
        'hum_max': float('-inf'),
        'total_lecturas': 0,
        'errores': 0
    })
    return jsonify({'success': True, 'message': 'Histórico limpiado correctamente'})

@app.route('/api/exportar')
def exportar_datos():
    """Exporta el histórico en formato JSON"""
    return jsonify({
        'historial': historial,
        'estadisticas': {
            'temp_min': estadisticas['temp_min'],
            'temp_max': estadisticas['temp_max'],
            'hum_min': estadisticas['hum_min'],
            'hum_max': estadisticas['hum_max'],
            'total_lecturas': estadisticas['total_lecturas'],
            'errores': estadisticas['errores']
        },
        'exportado_en': datetime.now().isoformat()
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint no encontrado'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Error interno del servidor'}), 500

if __name__ == '__main__':
    PUERTO = 8080  # Cambiado a puerto 8080
    
    print("\n" + "="*60)
    print("🚀 DASHBOARD ESP32 - DHT11")
    print("="*60)
    print(f"📡 ESP32 IP: {ESP32_IP}")
    print(f"🌐 Dashboard URLs:")
    print(f"   http://127.0.0.1:{PUERTO}")
    print(f"   http://localhost:{PUERTO}")
    print(f"📊 API Endpoints:")
    print(f"   - GET  /api/datos        - Datos actuales")
    print(f"   - GET  /api/historial    - Histórico completo")
    print(f"   - GET  /api/estadisticas - Estadísticas")
    print(f"   - POST /api/limpiar      - Limpiar histórico")
    print(f"   - GET  /api/exportar     - Exportar datos JSON")
    print("="*60)
    print("💡 Presiona Ctrl+C para detener el servidor\n")
    
    # Intentar múltiples puertos si está ocupado
    import socket
    def puerto_disponible(puerto):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        resultado = sock.connect_ex(('127.0.0.1', puerto))
        sock.close()
        return resultado != 0
    
    puertos = [8080, 8081, 8082, 5001, 5002, 3000]
    puerto_final = None
    
    for p in puertos:
        if puerto_disponible(p):
            puerto_final = p
            break
    
    if puerto_final:
        print(f"✅ Usando puerto {puerto_final}\n")
        app.run(debug=False, host='0.0.0.0', port=puerto_final, threaded=True)
    else:
        print("❌ No se encontró un puerto disponible. Intenta cerrar otras aplicaciones.\n")
        app.run(debug=False, host='0.0.0.0', port=8080, threaded=True)