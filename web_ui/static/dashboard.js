/**
 * PLC 产线仿真仪表盘 JavaScript - 简化版
 */

// 全局状态
let updateInterval = null;

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    console.log('仪表盘初始化...');
    setupEventListeners();
    startAutoUpdate();
    // 立即更新一次
    updateAll();
});

// 设置事件监听
function setupEventListeners() {
    document.getElementById('btn-start').addEventListener('click', () => sendCommand('start'));
    document.getElementById('btn-stop').addEventListener('click', () => sendCommand('stop'));
    document.getElementById('btn-pause').addEventListener('click', () => sendCommand('pause'));
    document.getElementById('btn-resume').addEventListener('click', () => sendCommand('resume'));
    document.getElementById('btn-reset').addEventListener('click', () => sendCommand('reset'));
    document.getElementById('btn-random-fault').addEventListener('click', toggleRandomFaults);
    document.getElementById('btn-clear-faults').addEventListener('click', clearAllFaults);
    document.getElementById('btn-inject-fault').addEventListener('click', injectFault);
    
    document.getElementById('fault-severity').addEventListener('input', (e) => {
        document.getElementById('severity-value').textContent = e.target.value + '%';
    });
}

// 发送控制命令
async function sendCommand(action) {
    try {
        const response = await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action })
        });
        const result = await response.json();
        addLog(result.message, result.success ? 'info' : 'error');
    } catch (error) {
        addLog(`命令失败: ${error.message}`, 'error');
    }
}

// 切换随机故障
async function toggleRandomFaults() {
    const btn = document.getElementById('btn-random-fault');
    const enabled = btn.classList.contains('active');
    
    try {
        await fetch('/api/faults/random', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled: !enabled, probability: 0.005 })
        });
        
        if (!enabled) {
            btn.classList.add('active');
            btn.textContent = '🎲 随机故障 (开)';
            addLog('随机故障已启用', 'warning');
        } else {
            btn.classList.remove('active');
            btn.textContent = '🎲 随机故障';
            addLog('随机故障已禁用', 'info');
        }
    } catch (error) {
        addLog(`操作失败: ${error.message}`, 'error');
    }
}

// 清除所有故障
async function clearAllFaults() {
    try {
        await fetch('/api/faults/clear_all', { method: 'POST' });
        addLog('所有故障已清除', 'info');
    } catch (error) {
        addLog(`清除失败: ${error.message}`, 'error');
    }
}

// 注入故障
async function injectFault() {
    const template = document.getElementById('fault-template').value;
    const target = document.getElementById('fault-target').value;
    const severity = document.getElementById('fault-severity').value / 100;
    
    if (!template || !target) {
        addLog('请选择故障模板并输入目标变量', 'warning');
        return;
    }
    
    try {
        const response = await fetch('/api/faults', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ type: template, target, severity })
        });
        const result = await response.json();
        if (result.success) {
            addLog(`故障已注入: ${template} -> ${target}`, 'warning');
        } else {
            addLog(`故障注入失败: ${result.message}`, 'error');
        }
    } catch (error) {
        addLog(`注入失败: ${error.message}`, 'error');
    }
}

// 开始自动更新
function startAutoUpdate() {
    updateInterval = setInterval(updateAll, 500);
}

// 更新所有数据
async function updateAll() {
    try {
        // 并行获取所有数据
        const [statusResp, statesResp, faultsResp] = await Promise.all([
            fetch('/api/status'),
            fetch('/api/states'),
            fetch('/api/faults')
        ]);
        
        const status = await statusResp.json();
        const states = await statesResp.json();
        const faults = await faultsResp.json();
        
        // 更新界面
        updateStatus(status);
        updateStates(states);
        updateFaults(faults);
        
    } catch (error) {
        console.error('更新失败:', error);
    }
}

// 更新状态显示
function updateStatus(data) {
    const statusBadge = document.getElementById('sim-status');
    const engine = data.engine;
    
    if (engine.running && !engine.paused) {
        statusBadge.textContent = '运行中';
        statusBadge.className = 'status-badge running';
    } else if (engine.paused) {
        statusBadge.textContent = '已暂停';
        statusBadge.className = 'status-badge paused';
    } else {
        statusBadge.textContent = '已停止';
        statusBadge.className = 'status-badge stopped';
    }
    
    document.getElementById('sim-time').textContent = 
        `仿真时间: ${engine.sim_time.toFixed(1)}s`;
    document.getElementById('cycle-count').textContent = 
        `周期: ${engine.cycle_count.toLocaleString()}`;
    
    // 更新通信状态
    const commDiv = document.getElementById('comm-status');
    commDiv.innerHTML = `
        <div class="comm-item">
            <div class="name">OPC UA</div>
            <div class="status ${data.opc_server.running ? 'online' : 'offline'}">
                ${data.opc_server.running ? '在线' : '离线'}
            </div>
        </div>
        <div class="comm-item">
            <div class="name">Modbus TCP</div>
            <div class="status ${data.modbus_server.running ? 'online' : 'offline'}">
                ${data.modbus_server.running ? '在线' : '离线'}
            </div>
        </div>
    `;
}

// 更新仿真状态
function updateStates(states) {
    updateSiloGrid(states);
    updateScaleGrid(states);
    updateReactorGrid(states);
    updateTankGrid(states);
    updateFillingInfo(states);
    updatePalletInfo(states);
}

// 更新料仓网格
function updateSiloGrid(states) {
    const grid = document.getElementById('silo-grid');
    let html = '';
    
    for (let i = 1; i <= 6; i++) {
        const id = `S${i.toString().padStart(2, '0')}`;
        const key = `silo_${id}.level_pct`;
        const level = parseFloat(states[key]) || 0;
        const levelClass = level > 90 ? 'high' : level < 10 ? 'low' : '';
        
        html += `
            <div class="silo-item">
                <div class="name">料仓 ${id}</div>
                <div class="value">${level.toFixed(1)}%</div>
                <div class="progress-bar">
                    <div class="progress-fill ${levelClass}" style="width: ${Math.min(100, Math.max(0, level))}%"></div>
                </div>
            </div>
        `;
    }
    
    grid.innerHTML = html;
}

// 更新秤网格
function updateScaleGrid(states) {
    const grid = document.getElementById('scale-grid');
    let html = '';
    
    for (let i = 1; i <= 6; i++) {
        const id = `W${i.toString().padStart(2, '0')}`;
        const weightKey = `scale_${id}.weight_kg`;
        const stableKey = `scale_${id}.stable`;
        
        // API 返回的已经是实际重量值 (kg)
        const weight = parseFloat(states[weightKey]) || 0;
        const stable = states[stableKey] === true;
        
        html += `
            <div class="scale-item">
                <div class="name">秤 ${id} ${stable ? '✓' : '...'}</div>
                <div class="value">${weight.toFixed(2)} kg</div>
            </div>
        `;
    }
    
    grid.innerHTML = html;
}

// 更新反应釜网格
function updateReactorGrid(states) {
    const grid = document.getElementById('reactor-grid');
    let html = '';
    
    for (let i = 1; i <= 3; i++) {
        const id = `R${i.toString().padStart(2, '0')}`;
        const tempKey = `reactor_${id}.temp_c`;
        const pressureKey = `reactor_${id}.pressure_bar`;
        const agitatorKey = `reactor_${id}.agitator_running`;
        
        // API 返回的已经是实际值
        const temp = parseFloat(states[tempKey]) || 0;
        const pressure = parseFloat(states[pressureKey]) || 0;
        const agitator = states[agitatorKey] === true;
        
        html += `
            <div class="reactor-item">
                <div class="name">反应釜 ${id} ${agitator ? '🔄' : ''}</div>
                <div class="value">${temp.toFixed(1)}°C</div>
                <div style="font-size: 0.75rem; color: var(--text-muted);">
                    ${pressure.toFixed(2)} bar
                </div>
            </div>
        `;
    }
    
    grid.innerHTML = html;
}

// 更新成品罐网格
function updateTankGrid(states) {
    const grid = document.getElementById('tank-grid');
    let html = '';
    
    for (let i = 1; i <= 3; i++) {
        const id = `T${i.toString().padStart(2, '0')}`;
        const key = `tank_${id}.level_pct`;
        // API 返回的已经是百分比值
        const level = parseFloat(states[key]) || 0;
        const levelClass = level > 90 ? 'high' : level < 10 ? 'low' : '';
        
        html += `
            <div class="tank-item">
                <div class="name">成品罐 ${id}</div>
                <div class="value">${level.toFixed(1)}%</div>
                <div class="progress-bar">
                    <div class="progress-fill ${levelClass}" style="width: ${Math.min(100, Math.max(0, level))}%"></div>
                </div>
            </div>
        `;
    }
    
    grid.innerHTML = html;
}

// 更新灌装信息
function updateFillingInfo(states) {
    const div = document.getElementById('filling-info');
    const bottlePresent = states['filling_station.bottle_present'] === true;
    // API 返回的已经是实际重量值 (g)
    const weight = parseFloat(states['filling_station.current_weight_g']) || 0;
    const count = parseInt(states['filling_station.bottle_count']) || 0;
    const running = states['filling_conveyor.running'] === true;
    
    div.innerHTML = `
        <div class="info-item">
            <div class="label">输送状态</div>
            <div class="value">${running ? '运行' : '停止'}</div>
        </div>
        <div class="info-item">
            <div class="label">有瓶检测</div>
            <div class="value">${bottlePresent ? '✓ 有瓶' : '✗ 无瓶'}</div>
        </div>
        <div class="info-item">
            <div class="label">当前重量</div>
            <div class="value">${weight.toFixed(1)} g</div>
        </div>
        <div class="info-item">
            <div class="label">灌装计数</div>
            <div class="value">${count} 瓶</div>
        </div>
    `;
}

// 更新码垛信息
function updatePalletInfo(states) {
    const div = document.getElementById('pallet-info');
    const robotReady = states['robot.ready'] === true;
    const robotBusy = states['robot.busy'] === true;
    const robotFault = states['robot.fault'] === true;
    const boxPresent = states['palletizing_station.box_present'] === true;
    const boxCount = parseInt(states['palletizing_station.box_count']) || 0;
    const palletFull = states['palletizing_station.pallet_full'] === true;
    
    let robotStatus = '就绪';
    let robotIcon = '✓';
    if (robotFault) {
        robotStatus = '故障';
        robotIcon = '⚠️';
    } else if (robotBusy) {
        robotStatus = '工作中';
        robotIcon = '🔄';
    }
    
    div.innerHTML = `
        <div class="info-item">
            <div class="label">机器人</div>
            <div class="value">${robotIcon} ${robotStatus}</div>
        </div>
        <div class="info-item">
            <div class="label">有箱检测</div>
            <div class="value">${boxPresent ? '✓ 有箱' : '✗ 无箱'}</div>
        </div>
        <div class="info-item">
            <div class="label">码垛计数</div>
            <div class="value">${boxCount} 箱</div>
        </div>
        <div class="info-item">
            <div class="label">托盘状态</div>
            <div class="value">${palletFull ? '已满' : '未满'}</div>
        </div>
    `;
}

// 更新故障列表
function updateFaults(data) {
    const listDiv = document.getElementById('fault-list');
    
    if (!data.faults || data.faults.length === 0) {
        listDiv.innerHTML = '<div style="color: var(--text-muted); text-align: center; padding: 1rem;">无活动故障</div>';
        return;
    }
    
    let html = '';
    for (const fault of data.faults) {
        html += `
            <div class="fault-item">
                <div class="fault-info">
                    <div class="fault-name">${fault.name}</div>
                    <div class="fault-detail">
                        类型: ${fault.type} | 目标: ${fault.target} | 
                        严重度: ${(fault.severity * 100).toFixed(0)}% |
                        已持续: ${fault.elapsed.toFixed(0)}s
                    </div>
                </div>
                <button class="btn-remove" onclick="removeFault('${fault.id}')">移除</button>
            </div>
        `;
    }
    
    listDiv.innerHTML = html;
}

// 移除故障
async function removeFault(faultId) {
    try {
        await fetch(`/api/faults/${faultId}`, { method: 'DELETE' });
        addLog(`故障 ${faultId} 已移除`, 'info');
    } catch (error) {
        addLog(`移除失败: ${error.message}`, 'error');
    }
}

// 添加日志
function addLog(message, type = 'info') {
    const logList = document.getElementById('log-list');
    const time = new Date().toLocaleTimeString();
    
    const logItem = document.createElement('div');
    logItem.className = `log-item ${type}`;
    logItem.innerHTML = `<span class="time">[${time}]</span>${message}`;
    
    logList.insertBefore(logItem, logList.firstChild);
    
    // 限制日志数量
    while (logList.children.length > 50) {
        logList.removeChild(logList.lastChild);
    }
}
