$(document).ready(function () {

    function getCsrfToken() {
        return window.CSRF_TOKEN || $('meta[name="csrf-token"]').attr('content') || $('input[name="csrf_token"]').first().val() || '';
    }

    $.ajaxSetup({
        beforeSend: function (xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                var token = getCsrfToken();
                if (token) {
                    xhr.setRequestHeader('X-CSRFToken', token);
                }
            }
        }
    });

    function formatPrice(price) {
        var num = parseFloat(price);
        if (isNaN(num)) return '0.00';
        return num.toFixed(2);
    }

    var quoteData = [];

    function updateGrandTotal() {
        var total = 0;
        quoteData.forEach(function (item) {
            total += item.subtotal;
        });
        $('#grand-total').text(total.toFixed(2));
    }

    function renderQuoteTable() {
        var tbody = $('#quote-body');
        tbody.empty();

        if (quoteData.length === 0) {
            tbody.html('<tr id="empty-row"><td colspan="5" class="text-center text-muted">No products added yet</td></tr>');
            updateGrandTotal();
            return;
        }

        quoteData.forEach(function (item) {
            var row = $('<tr>');
            row.append('<td><span class="product-name-cell">' + $('<span>').text(item.product_name).html() + '</span></td>');
            var qtyCell = $('<td>');
            var qtyInput = $('<input>', {
                type: 'number',
                class: 'form-control qty-input',
                value: item.qty,
                min: 1,
                step: 1
            });
            qtyInput.on('input', function () {
                var val = parseInt($(this).val()) || 0;
                if (val < 1) val = 1;
                item.qty = val;
                item.subtotal = item.qty * item.unit_price;
                row.find('.subtotal-display').text(item.subtotal.toFixed(2));
                updateGrandTotal();
            });
            qtyCell.append(qtyInput);
            row.append(qtyCell);
            row.append('<td class="price-display">' + item.unit_price.toFixed(2) + '</td>');
            row.append('<td class="subtotal-display">' + item.subtotal.toFixed(2) + '</td>');

            var actionCell = $('<td class="text-center">');
            var delBtn = $('<button>', {
                class: 'btn btn-danger btn-sm',
                text: 'Del'
            });
            delBtn.on('click', function () {
                for (var i = 0; i < quoteData.length; i++) {
                    if (quoteData[i] === item) {
                        quoteData.splice(i, 1);
                        break;
                    }
                }
                renderQuoteTable();
            });
            actionCell.append(delBtn);
            row.append(actionCell);

            tbody.append(row);
        });

        updateGrandTotal();
    }

    $('#product-select').select2({
        theme: 'bootstrap-5',
        placeholder: 'Type to search products...',
        allowClear: true,
        minimumInputLength: 0,
        ajax: {
            url: '/api/products/search',
            dataType: 'json',
            delay: 250,
            data: function (params) {
                return { q: params.term };
            },
            processResults: function (data) {
                return { results: data };
            },
            cache: true
        },
        templateResult: function (repo) {
            if (repo.loading) return repo.text;
            return $('<span>').text(repo.text + ' (' + repo.sku + ') - $' + formatPrice(repo.price));
        },
        templateSelection: function (repo) {
            return repo.text || 'Type to search...';
        }
    });

    function getQuoteItemByProductId(productId) {
        for (var i = 0; i < quoteData.length; i++) {
            if (quoteData[i].product_id === productId) return i;
        }
        return -1;
    }

    $('#add-product-btn').on('click', function () {
        var selected = $('#product-select').select2('data');
        if (selected.length === 0 || !selected[0].id) {
            alert('Please select a product first.');
            return;
        }

        var product = selected[0];
        var existingIdx = getQuoteItemByProductId(product.id);

        if (existingIdx >= 0) {
            quoteData[existingIdx].qty += 1;
            quoteData[existingIdx].subtotal = quoteData[existingIdx].qty * quoteData[existingIdx].unit_price;
            renderQuoteTable();
        } else {
            quoteData.push({
                product_id: product.id,
                product_name: product.text,
                sku: product.sku,
                qty: 1,
                unit_price: parseFloat(product.price) || 0,
                subtotal: parseFloat(product.price) || 0
            });
            renderQuoteTable();
        }

        $('#product-select').val(null).trigger('change');
    });

    $('#export-btn').on('click', function () {
        if (quoteData.length === 0) {
            alert('Please add at least one product.');
            return;
        }

        var items = quoteData.map(function (item) {
            return { product_id: item.product_id, qty: item.qty };
        });

        $('#export-btn').prop('disabled', true).text('Exporting...');

        $.ajax({
            url: '/quotes/export',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ items: items }),
            headers: { 'X-CSRFToken': getCsrfToken() },
            xhrFields: { responseType: 'blob' },
            success: function (blob, status, xhr) {
                var disposition = xhr.getResponseHeader('Content-Disposition');
                var filename = 'quotation.xlsx';
                if (disposition) {
                    var match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
                    if (match && match[1]) {
                        filename = match[1].replace(/['"]/g, '');
                    }
                }
                var url = window.URL.createObjectURL(blob);
                var a = document.createElement('a');
                a.href = url;
                a.download = filename;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
            },
            error: function (xhr) {
                var msg = 'Export failed.';
                try {
                    var resp = JSON.parse(xhr.responseText);
                    if (resp.error) msg = resp.error;
                } catch (e) {}
                alert(msg);
            },
            complete: function () {
                $('#export-btn').prop('disabled', false).text('Export XLSX');
            }
        });
    });

    /* === Admin Page === */

    var selectedUserId = null;

    $('#user-select').select2({
        theme: 'bootstrap-5',
        placeholder: 'Type to search users...',
        allowClear: true,
        minimumInputLength: 0,
        ajax: {
            url: '/admin/api/users/search',
            dataType: 'json',
            delay: 250,
            data: function (params) {
                return { q: params.term };
            },
            processResults: function (data) {
                return { results: data };
            },
            cache: true
        }
    });

    $('#user-select').on('change', function () {
        var data = $(this).select2('data');
        if (data.length === 0 || !data[0].id) {
            selectedUserId = null;
            $('#prices-section').hide();
            return;
        }
        adminProductFilter = {};
        adminProductFilterActive = false;
        updateAdminFilterButton();
        selectedUserId = data[0].id;
        $('#selected-username').text(data[0].text);
        loadUserPrices(selectedUserId);
        $('#prices-section').show();
    });

    function loadUserPrices(userId) {
        $.get('/admin/api/users/' + userId + '/prices', function (data) {
            renderPricesTable(data);
        }).fail(function () {
            alert('Failed to load prices.');
        });
    }

    var pricesData = [];

    function renderPricesTable(prices) {
        pricesData = prices.map(function (p) {
            return {
                id: p.id,
                product_id: p.product_id,
                product_name: p.product_name,
                sku: p.sku,
                price: p.price
            };
        });

        var tbody = $('#prices-body');
        tbody.empty();

        var displayData = pricesData;
        if (adminProductFilterActive) {
            displayData = pricesData.filter(function (p) {
                return adminProductFilter[p.product_id];
            });
        }

        if (displayData.length === 0) {
            var msg = adminProductFilterActive
                ? 'No products match the current filter'
                : 'No prices configured for this user';
            tbody.html('<tr><td colspan="3" class="text-center text-muted">' + msg + '</td></tr>');
            return;
        }

        displayData.forEach(function (item, index) {
            addPriceRow(item, index);
        });
    }

    function addPriceRow(item, index) {
        var tbody = $('#prices-body');
        var row = $('<tr>');

        if (index === undefined) index = pricesData.length - 1;

        var productCell = $('<td>');
        if (item.product_id) {
            productCell.html('<span class="product-name-cell">' + $('<span>').text(item.product_name + (item.sku ? ' (' + item.sku + ')' : '')).html() + '</span>');
        } else {
            var nameInput = $('<input>', {
                type: 'text',
                class: 'form-control product-name-input',
                value: item.product_name || ''
            });
            nameInput.on('input', function () {
                item.product_name = $(this).val();
            });
            productCell.append(nameInput);
        }
        row.append(productCell);

        var priceCell = $('<td>');
        var priceInput = $('<input>', {
            type: 'number',
            class: 'form-control',
            step: '0.01',
            min: '0',
            value: item.price || ''
        });
        priceCell.append(priceInput);
        row.append(priceCell);

        var actionCell = $('<td class="text-center">');
        var delBtn = $('<button>', {
            class: 'btn btn-danger btn-sm',
            text: 'Del'
        });
        delBtn.on('click', function () {
            var idx = pricesData.indexOf(item);
            if (idx >= 0) {
                if (item.id) {
                    $.ajax({
                        url: '/admin/api/users/' + selectedUserId + '/prices/delete',
                        method: 'POST',
                        contentType: 'application/json',
                        headers: { 'X-CSRFToken': getCsrfToken() },
                        data: JSON.stringify({ price_id: item.id }),
                        success: function () {
                            pricesData.splice(idx, 1);
                            renderPricesTable(pricesData.map(function (p) {
                                return { id: p.id, product_id: p.product_id, product_name: p.product_name, sku: p.sku, price: p.price };
                            }));
                        },
                        error: function () {
                            alert('Failed to delete price record.');
                        }
                    });
                } else {
                    pricesData.splice(idx, 1);
                    renderPricesTable(pricesData.map(function (p) {
                        return { id: p.id, product_id: p.product_id, product_name: p.product_name, sku: p.sku, price: p.price };
                    }));
                }
            }
        });
        actionCell.append(delBtn);
        row.append(actionCell);

        tbody.append(row);
    }

    $('#admin-add-product-btn').on('click', function () {
        var name = $('#admin-product-input').val().trim();
        if (!name) {
            alert('Please enter a product name.');
            return;
        }
        var exists = pricesData.some(function (p) {
            return p.product_name.toLowerCase() === name.toLowerCase();
        });
        if (exists) {
            alert('This product is already in the list.');
            $('#admin-product-input').val('');
            return;
        }
        var newItem = {
            id: null,
            product_id: null,
            product_name: name,
            sku: '',
            price: '',
        };
        pricesData.push(newItem);
        if ($('#prices-body tr').length === 1 && $('#prices-body td.text-muted').length > 0) {
            $('#prices-body').empty();
        }
        addPriceRow(newItem);
        $('#admin-product-input').val('').focus();
    });

    $('#save-prices-btn').on('click', function () {
        var rows = [];
        var errors = [];

        $('#prices-body tr').each(function () {
            var row = $(this);
            var productSelect = row.find('.product-select');
            var priceInput = row.find('input[type="number"]');

            var productId = null;
            var productName = '';
            var productSku = '';

            var nameSpan = row.find('.product-name-cell');
            if (nameSpan.length > 0) {
                var idx = $('.product-name-cell').index(nameSpan);
                var dataItem = pricesData[idx];
                if (dataItem) {
                    productId = dataItem.product_id;
                    productName = dataItem.product_name;
                    productSku = dataItem.sku || '';
                }
            } else {
                productName = row.find('.product-name-input').val().trim();
                if (!productName) return;
            }

            if (!productId) return;

            var price = priceInput.val();
            if (price === '' || isNaN(parseFloat(price)) || parseFloat(price) < 0) {
                errors.push('Invalid price for product ' + productName);
                return;
            }

            var rowData = { price: parseFloat(price).toFixed(2) };
            if (productId) {
                rowData.product_id = productId;
            } else {
                rowData.product_name = productName;
                rowData.sku = productSku;
            }
            rows.push(rowData);
        });

        if (rows.length === 0) {
            $('#save-status').text('No changes to save.').removeClass('text-success').addClass('text-warning');
            return;
        }

        $('#save-prices-btn').prop('disabled', true);
        $('#save-status').text('Saving...').removeClass('text-success text-warning text-danger');

        $.ajax({
            url: '/admin/api/users/' + selectedUserId + '/prices/save',
            method: 'POST',
            contentType: 'application/json',
            headers: { 'X-CSRFToken': getCsrfToken() },
            data: JSON.stringify({ items: rows }),
            success: function (response) {
                var msg = 'Saved ' + response.success + ' records.';
                if (response.errors && response.errors.length > 0) {
                    msg += ' Errors: ' + response.errors.join('; ');
                }
                $('#save-status').text(msg).removeClass('text-warning text-danger').addClass('text-success');
                loadUserPrices(selectedUserId);
            },
            error: function (xhr) {
                var msg = 'Save failed.';
                try {
                    var resp = JSON.parse(xhr.responseText);
                    if (resp.error) msg = resp.error;
                } catch (e) {}
                $('#save-status').text(msg).removeClass('text-success text-warning').addClass('text-danger');
            },
            complete: function () {
                $('#save-prices-btn').prop('disabled', false);
            }
        });
    });

    $('#import-form').on('submit', function (e) {
        e.preventDefault();

        var fileInput = $('#import-file')[0];
        if (!fileInput.files || fileInput.files.length === 0) {
            alert('Please select a file.');
            return;
        }

        var formData = new FormData();
        formData.append('file', fileInput.files[0]);
        formData.append('csrf_token', $('input[name="csrf_token"]').val());

        $('#import-results').hide();

        $.ajax({
            url: '/admin/users/' + selectedUserId + '/prices/import',
            method: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            success: function (response) {
                showImportResults(response);
            },
            error: function (xhr) {
                var msg = 'Import failed.';
                try {
                    var resp = JSON.parse(xhr.responseText);
                    if (resp.error) msg = resp.error;
                } catch (e) {}
                alert(msg);
            }
        });
    });

    function showImportResults(result) {
        var html = '<div class="card">';
        html += '<div class="card-body">';
        html += '<p><strong>File:</strong> ' + (result.filename || 'N/A') + '</p>';
        html += '<p><strong>Target User:</strong> ' + (result.target_user || 'N/A') + '</p>';
        html += '<hr>';

        html += '<div class="row">';
        html += '<div class="col"><strong>Total Rows:</strong> ' + (result.total || 0) + '</div>';
        html += '<div class="col import-result-success"><strong>New:</strong> ' + (result.new || 0) + '</div>';
        html += '<div class="col import-result-success"><strong>Updated:</strong> ' + (result.updated || 0) + '</div>';
        html += '<div class="col"><strong>Skipped:</strong> ' + (result.skipped || 0) + '</div>';
        html += '<div class="col import-result-error"><strong>Failed:</strong> ' + (result.failed || 0) + '</div>';
        html += '</div>';

        if (result.errors && result.errors.length > 0) {
            html += '<hr>';
            html += '<h6>Errors:</h6>';
            html += '<div class="error-list"><ul class="list-unstyled mb-0">';
            result.errors.forEach(function (err) {
                html += '<li class="import-result-error small">- ' + $('<span>').text(err).html() + '</li>';
            });
            html += '</ul></div>';
        }

        html += '</div></div>';

        $('#import-results-content').html(html);
        $('#import-results').show();

        loadUserPrices(selectedUserId);
    }

    /* === Admin Product Filter === */

    var adminProductFilter = {};
    var adminProductFilterActive = false;

    function getAdminFilterProducts() {
        var seen = {};
        var result = [];
        pricesData.forEach(function (item) {
            if (!seen[item.product_id]) {
                seen[item.product_id] = true;
                result.push(item);
            }
        });
        return result;
    }

    function updateAdminFilterButton() {
        var count = 0;
        for (var k in adminProductFilter) {
            if (adminProductFilter[k]) count++;
        }
        var $btn = $('#admin-product-filter-btn');
        var $badge = $('#admin-product-filter-count');
        if (count > 0) {
            $btn.removeClass('btn-outline-secondary').addClass('btn-primary');
            $badge.text(count).show();
        } else {
            $btn.removeClass('btn-primary').addClass('btn-outline-secondary');
            $badge.hide();
        }
    }

    function buildAdminFilterModal() {
        var products = getAdminFilterProducts();
        var $list = $('#admin-filter-list');
        var searchTerm = $('#admin-filter-search').val().toLowerCase().trim();
        $list.empty();

        var matchCount = 0;
        products.forEach(function (item) {
            var name = (item.product_name || '') + ' (' + (item.sku || '') + ')';
            if (searchTerm && name.toLowerCase().indexOf(searchTerm) < 0) {
                return;
            }
            matchCount++;
            var checked = adminProductFilterActive && adminProductFilter[item.product_id] ? 'checked' : '';
            var label = $('<label>', {
                class: 'd-block mb-1 ps-1 product-filter-item'
            });
            var cb = $('<input>', {
                type: 'checkbox',
                class: 'form-check-input me-2',
                value: item.product_id,
                checked: !!checked
            });
            label.append(cb);
            label.append(document.createTextNode(item.product_name + ' (' + item.sku + ')'));
            $list.append(label);
        });

        if (matchCount === 0) {
            $('#admin-filter-no-match').show();
        } else {
            $('#admin-filter-no-match').hide();
        }
    }

    function applyAdminFilter() {
        var newFilter = {};
        var anyChecked = false;
        $('#admin-filter-list input[type="checkbox"]').each(function () {
            var pid = parseInt($(this).val());
            if ($(this).prop('checked')) {
                newFilter[pid] = true;
                anyChecked = true;
            }
        });
        if (anyChecked) {
            adminProductFilter = newFilter;
            adminProductFilterActive = true;
        } else {
            adminProductFilter = {};
            adminProductFilterActive = false;
        }
        renderPricesTable(pricesData);
        updateAdminFilterButton();
        $('#admin-product-filter-modal').modal('hide');
    }

    function resetAdminFilter() {
        adminProductFilter = {};
        adminProductFilterActive = false;
        $('#admin-filter-search').val('');
        renderPricesTable(pricesData);
        updateAdminFilterButton();
        $('#admin-product-filter-modal').modal('hide');
    }

    $('#admin-product-filter-btn').on('click', function () {
        $('#admin-filter-search').val('');
        buildAdminFilterModal();
        $('#admin-product-filter-modal').modal('show');
    });

    $('#admin-filter-search').on('input', function () {
        buildAdminFilterModal();
    });

    $('#admin-filter-apply').on('click', applyAdminFilter);

    $('#admin-filter-reset').on('click', resetAdminFilter);

});
