// 电商竞品监控系统 - 前端 JavaScript

const API_BASE = '/api';

// ========== 工具函数 ==========

async function apiGet(endpoint) {
    try {
        const response = await fetch(API_BASE + endpoint);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('API GET 错误:', error);
        alert('请求失败: ' + error.message);
        throw error;
    }
}

async function apiPost(endpoint, data) {
    try {
        const response = await fetch(API_BASE + endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || `HTTP ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('API POST 错误:', error);
        alert('操作失败: ' + error.message);
        throw error;
    }
}

async function apiPut(endpoint, data) {
    try {
        const response = await fetch(API_BASE + endpoint, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || `HTTP ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('API PUT 错误:', error);
        alert('更新失败: ' + error.message);
        throw error;
    }
}

async function apiDelete(endpoint) {
    try {
        const response = await fetch(API_BASE + endpoint, {
            method: 'DELETE'
        });
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || `HTTP ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('API DELETE 错误:', error);
        alert('删除失败: ' + error.message);
        throw error;
    }
}

function formatDateTime(isoString) {
    if (!isoString) return '-';
    const date = new Date(isoString);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatPrice(price) {
    return price != null ? `¥${parseFloat(price).toFixed(2)}` : '-';
}

// ========== 标签页切换 ==========

function switchTab(tabName) {
    // 切换标签高亮
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });
    event.target.classList.add('active');

    // 切换内容显示
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(tabName).classList.add('active');

    // 加载对应内容
    if (tabName === 'dashboard') {
        loadDashboard();
    } else if (tabName === 'products') {
        loadProducts();
    } else if (tabName === 'competitors') {
        loadCompetitorsByProduct();
    } else if (tabName === 'history') {
        loadHistory();
    }
}

// ========== 仪表板 ==========

async function loadDashboard() {
    await loadStats();
    await loadLatestData();
}

async function loadStats() {
    try {
        const stats = await apiGet('/monitoring/stats');
        document.getElementById('stat-products').textContent = stats.total_products || 0;
        document.getElementById('stat-competitors').textContent = stats.total_competitors || 0;
        document.getElementById('stat-records').textContent = stats.total_records || 0;
        document.getElementById('stat-24h').textContent = stats.records_last_24h || 0;
    } catch (error) {
        console.error('加载统计信息失败:', error);
    }
}

async function loadLatestData() {
    const container = document.getElementById('latest-data');
    container.innerHTML = '<div class="loading">加载中...</div>';

    try {
        const result = await apiGet('/monitoring/latest');
        const data = result.data || [];

        if (data.length === 0) {
            container.innerHTML = '<div class="empty-state">暂无监控数据</div>';
            return;
        }

        let html = '<table class="data-table"><thead><tr>';
        html += '<th>产品ID</th><th>竞品名称</th><th>价格</th><th>库存</th><th>促销</th><th>更新时间</th>';
        html += '</tr></thead><tbody>';

        data.forEach(item => {
            html += '<tr>';
            html += `<td>${item.product_id}</td>`;
            html += `<td>${item.competitor_name}</td>`;
            html += `<td>${formatPrice(item.price)}</td>`;
            html += `<td>${item.stock_status || '-'}</td>`;
            html += `<td>${item.promo_text || '-'}</td>`;
            html += `<td>${formatDateTime(item.timestamp)}</td>`;
            html += '</tr>';
        });

        html += '</tbody></table>';
        container.innerHTML = html;

    } catch (error) {
        container.innerHTML = '<div class="empty-state">加载失败</div>';
    }
}

async function refreshDashboard() {
    await loadDashboard();
    alert('数据已刷新');
}

async function runMonitoring() {
    if (!confirm('确定要立即执行监控任务吗？')) {
        return;
    }

    try {
        const result = await apiPost('/monitoring/run', {});
        alert(`监控任务已启动\n产品数: ${result.products_count}\n竞品数: ${result.competitors_count}`);

        // 3秒后刷新数据
        setTimeout(() => {
            loadDashboard();
        }, 3000);
    } catch (error) {
        console.error('启动监控失败:', error);
    }
}

// ========== 产品管理 ==========

async function loadProducts() {
    const container = document.getElementById('product-list');
    container.innerHTML = '<div class="loading">加载中...</div>';

    try {
        const result = await apiGet('/products');
        const products = result.products || [];

        if (products.length === 0) {
            container.innerHTML = '<div class="empty-state"><div class="empty-state-icon">📦</div><p>暂无产品，点击右上角添加产品</p></div>';
            return;
        }

        let html = '';
        products.forEach(product => {
            html += `
                <div class="product-card">
                    <div class="product-header">
                        <div class="product-title">${product.my_sku}</div>
                        <div class="product-actions">
                            <button class="btn btn-primary" onclick="editProduct('${product.product_id}')">编辑</button>
                            <button class="btn btn-danger" onclick="deleteProduct('${product.product_id}')">删除</button>
                        </div>
                    </div>
                    <div class="product-info">
                        <div class="info-item">
                            <div class="info-label">产品ID</div>
                            <div class="info-value">${product.product_id}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">我方售价</div>
                            <div class="info-value">${formatPrice(product.my_price)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">成本底线</div>
                            <div class="info-value">${formatPrice(product.cost_baseline)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">竞品数量</div>
                            <div class="info-value">${product.competitors?.length || 0} 个</div>
                        </div>
                    </div>
                    <div class="product-info">
                        <div class="info-item">
                            <div class="info-label">价格变动阈值</div>
                            <div class="info-value">${(product.alert_rules?.price_change_threshold || 0) * 100}%</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">库存预警线</div>
                            <div class="info-value">${product.alert_rules?.stock_low_threshold || 100} 件</div>
                        </div>
                    </div>
                </div>
            `;
        });

        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="empty-state">加载失败</div>';
    }
}

function showAddProductModal() {
    document.getElementById('productForm').reset();
    document.getElementById('product_id').disabled = false;
    document.querySelector('#productModal .modal-header').textContent = '添加产品';
    openModal('productModal');
}

async function editProduct(productId) {
    try {
        const product = await apiGet(`/products/${productId}`);

        document.getElementById('product_id').value = product.product_id;
        document.getElementById('product_id').disabled = true;
        document.getElementById('my_sku').value = product.my_sku;
        document.getElementById('my_price').value = product.my_price;
        document.getElementById('cost_baseline').value = product.cost_baseline;
        document.getElementById('price_threshold').value = (product.alert_rules?.price_change_threshold || 0.05) * 100;
        document.getElementById('stock_threshold').value = product.alert_rules?.stock_low_threshold || 100;

        document.querySelector('#productModal .modal-header').textContent = '编辑产品';
        openModal('productModal');
    } catch (error) {
        console.error('加载产品信息失败:', error);
    }
}

async function deleteProduct(productId) {
    if (!confirm(`确定要删除产品 ${productId} 吗？删除后无法恢复。`)) {
        return;
    }

    try {
        await apiDelete(`/products/${productId}`);
        alert('产品删除成功');
        loadProducts();
    } catch (error) {
        console.error('删除产品失败:', error);
    }
}

// ========== 竞品管理 ==========

async function loadCompetitorsByProduct() {
    const container = document.getElementById('competitors-by-product');
    container.innerHTML = '<div class="loading">加载中...</div>';

    try {
        const result = await apiGet('/products');
        const products = result.products || [];

        if (products.length === 0) {
            container.innerHTML = '<div class="empty-state"><div class="empty-state-icon">📦</div><p>暂无产品</p></div>';
            return;
        }

        let html = '';
        products.forEach(product => {
            const competitors = product.competitors || [];

            html += `
                <div class="product-card">
                    <div class="product-header">
                        <div class="product-title">${product.my_sku}</div>
                        <button class="btn btn-success" onclick="showAddCompetitorModal('${product.product_id}')">添加竞品</button>
                    </div>
                    <div class="competitor-section">
                        <div class="competitor-section-header">
                            <div class="competitor-section-title">竞品列表 (${competitors.length})</div>
                        </div>
            `;

            if (competitors.length === 0) {
                html += '<div style="text-align: center; padding: 20px; color: #999;">暂无竞品</div>';
            } else {
                competitors.forEach(comp => {
                    html += `
                        <div class="competitor-item">
                            <div class="competitor-item-header">
                                <div>
                                    <div class="competitor-name">${comp.name}</div>
                                    <div class="competitor-url">${comp.url}</div>
                                    ${comp.notes ? `<div class="competitor-url">${comp.notes}</div>` : ''}
                                </div>
                                <div style="display: flex; gap: 10px;">
                                    <button class="btn btn-primary" onclick="editCompetitor('${product.product_id}', '${comp.name}')">编辑</button>
                                    <button class="btn btn-danger" onclick="deleteCompetitor('${product.product_id}', '${comp.name}')">删除</button>
                                </div>
                            </div>
                        </div>
                    `;
                });
            }

            html += '</div></div>';
        });

        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="empty-state">加载失败</div>';
    }
}

function showAddCompetitorModal(productId) {
    document.getElementById('competitorForm').reset();
    document.getElementById('comp_product_id').value = productId;
    document.getElementById('comp_old_name').value = '';
    document.getElementById('comp_name').disabled = false;
    document.querySelector('#competitorModal .modal-header').textContent = '添加竞品';
    openModal('competitorModal');
}

async function editCompetitor(productId, competitorName) {
    try {
        const product = await apiGet(`/products/${productId}`);
        const competitor = product.competitors.find(c => c.name === competitorName);

        if (!competitor) {
            alert('竞品不存在');
            return;
        }

        document.getElementById('comp_product_id').value = productId;
        document.getElementById('comp_old_name').value = competitorName;
        document.getElementById('comp_name').value = competitor.name;
        document.getElementById('comp_name').disabled = true;
        document.getElementById('comp_url').value = competitor.url;
        document.getElementById('comp_notes').value = competitor.notes || '';

        document.querySelector('#competitorModal .modal-header').textContent = '编辑竞品';
        openModal('competitorModal');
    } catch (error) {
        console.error('加载竞品信息失败:', error);
    }
}

async function deleteCompetitor(productId, competitorName) {
    if (!confirm(`确定要删除竞品 ${competitorName} 吗？`)) {
        return;
    }

    try {
        await apiDelete(`/products/${productId}/competitors/${encodeURIComponent(competitorName)}`);
        alert('竞品删除成功');
        loadCompetitorsByProduct();
    } catch (error) {
        console.error('删除竞品失败:', error);
    }
}

// ========== 历史数据 ==========

async function loadHistory() {
    const container = document.getElementById('history-data');
    const days = document.getElementById('history-days').value;

    container.innerHTML = '<div class="loading">加载中...</div>';

    try {
        const result = await apiGet(`/monitoring/history?days=${days}&limit=200`);
        const data = result.data || [];

        if (data.length === 0) {
            container.innerHTML = '<div class="empty-state">暂无历史数据</div>';
            return;
        }

        let html = '<table class="data-table"><thead><tr>';
        html += '<th>时间</th><th>产品ID</th><th>竞品</th><th>价格</th><th>库存</th><th>促销</th><th>销量</th><th>评分</th>';
        html += '</tr></thead><tbody>';

        data.forEach(item => {
            html += '<tr>';
            html += `<td>${formatDateTime(item.timestamp)}</td>`;
            html += `<td>${item.product_id}</td>`;
            html += `<td>${item.competitor_name}</td>`;
            html += `<td>${formatPrice(item.price)}</td>`;
            html += `<td>${item.stock_status || '-'}</td>`;
            html += `<td>${item.promo_text || '-'}</td>`;
            html += `<td>${item.sales_volume || '-'}</td>`;
            html += `<td>${item.rating || '-'}</td>`;
            html += '</tr>';
        });

        html += '</tbody></table>';
        container.innerHTML = html;

    } catch (error) {
        container.innerHTML = '<div class="empty-state">加载失败</div>';
    }
}

// ========== 模态框 ==========

function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

// 点击模态框外部关闭
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });
});

// ========== 表单提交 ==========

document.getElementById('productForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const productId = document.getElementById('product_id').value;
    const isEdit = document.getElementById('product_id').disabled;

    const data = {
        product_id: productId,
        my_sku: document.getElementById('my_sku').value,
        my_price: parseFloat(document.getElementById('my_price').value),
        cost_baseline: parseFloat(document.getElementById('cost_baseline').value),
        competitors: [],
        alert_rules: {
            price_change_threshold: parseFloat(document.getElementById('price_threshold').value) / 100,
            stock_low_threshold: parseInt(document.getElementById('stock_threshold').value),
            promo_keywords: ["促销", "满减", "折扣", "买赠"]
        }
    };

    try {
        if (isEdit) {
            // 编辑模式：使用 PUT 并且只发送要更新的字段
            const updateData = {
                my_sku: data.my_sku,
                my_price: data.my_price,
                cost_baseline: data.cost_baseline,
                alert_rules: data.alert_rules
            };
            await apiPut(`/products/${productId}`, updateData);
        } else {
            // 新建模式
            await apiPost('/products', data);
        }

        alert(isEdit ? '产品更新成功' : '产品创建成功');
        closeModal('productModal');
        loadProducts();
    } catch (error) {
        console.error('保存产品失败:', error);
    }
});

document.getElementById('competitorForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const productId = document.getElementById('comp_product_id').value;
    const oldName = document.getElementById('comp_old_name').value;
    const isEdit = !!oldName;

    const data = {
        name: document.getElementById('comp_name').value,
        url: document.getElementById('comp_url').value,
        notes: document.getElementById('comp_notes').value
    };

    try {
        if (isEdit) {
            await apiPut(`/products/${productId}/competitors/${encodeURIComponent(oldName)}`, data);
        } else {
            await apiPost(`/products/${productId}/competitors`, data);
        }

        alert(isEdit ? '竞品更新成功' : '竞品添加成功');
        closeModal('competitorModal');
        loadCompetitorsByProduct();
    } catch (error) {
        console.error('保存竞品失败:', error);
    }
});

// ========== 初始化 ==========

// 页面加载时执行
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});
