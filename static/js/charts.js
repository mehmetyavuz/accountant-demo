/* Bağımlılıksız SVG grafikler: gruplanmış çubuk ve çizgi.
 * Veri, sayfadaki <script type="application/json"> etiketinden okunur:
 *   { type: 'bars' | 'line', labels: [...], tips: [...], series: [{ name, color, values }] }
 */
(function () {
    'use strict';

    var NS = 'http://www.w3.org/2000/svg';
    // Sayı biçimi sayfanın diline uyar: tr 1.234 ₺ · en ₺1,234
    var english = (document.documentElement.lang || 'tr').indexOf('en') === 0;
    var locale = english ? 'en-US' : 'tr-TR';
    var whole = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 });
    var compact = new Intl.NumberFormat(locale, { notation: 'compact', maximumFractionDigits: 1 });
    function money(value) { return english ? '₺' + whole.format(value) : whole.format(value) + ' ₺'; }

    function svg(name, attrs, parent) {
        var node = document.createElementNS(NS, name);
        for (var key in attrs) node.setAttribute(key, attrs[key]);
        if (parent) parent.appendChild(node);
        return node;
    }

    function html(name, className, parent) {
        var node = document.createElement(name);
        if (className) node.className = className;
        if (parent) parent.appendChild(node);
        return node;
    }

    // Eksen için "yuvarlak" bir adım: 1, 2 ya da 5 × 10^n.
    function niceStep(span, count) {
        var raw = span / count;
        var power = Math.pow(10, Math.floor(Math.log10(raw)));
        var unit = raw / power;
        return (unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 5 ? 5 : 10) * power;
    }

    function swatch(color, parent) {
        var node = html('i', 'swatch', parent);
        node.style.background = color;
        return node;
    }

    function render(host, config) {
        host.querySelectorAll('svg, .chart-tip').forEach(function (node) { node.remove(); });

        var width = host.clientWidth;
        var height = host.clientHeight;
        var margin = { top: 10, right: 10, bottom: 24, left: 48 };
        var plotW = width - margin.left - margin.right;
        var plotH = height - margin.top - margin.bottom;
        var count = config.labels.length;
        if (!count || plotW <= 0) return;

        var values = [].concat.apply([], config.series.map(function (s) { return s.values; }));
        var top = Math.max.apply(null, values.concat(0));
        var bottom = Math.min.apply(null, values.concat(0));
        var step = niceStep((top - bottom) || 1, 4);
        top = Math.ceil(top / step) * step;
        bottom = Math.floor(bottom / step) * step;

        var band = plotW / count;
        function x(index) { return margin.left + band * index + band / 2; }
        function y(value) { return margin.top + plotH * (top - value) / (top - bottom); }

        var root = svg('svg', { viewBox: '0 0 ' + width + ' ' + height, 'aria-hidden': 'true' }, host);

        for (var tick = bottom; tick <= top + step / 2; tick += step) {
            svg('line', { x1: margin.left, x2: width - margin.right, y1: y(tick), y2: y(tick),
                          'class': Math.abs(tick) < step / 2 ? 'zero' : 'grid' }, root);
            var label = svg('text', { x: margin.left - 8, y: y(tick) + 4, 'text-anchor': 'end' }, root);
            label.textContent = compact.format(tick);
        }

        var every = Math.ceil(count / Math.max(Math.floor(plotW / 44), 1));
        config.labels.forEach(function (text, index) {
            if (index % every) return;
            var label = svg('text', { x: x(index), y: height - 6, 'text-anchor': 'middle' }, root);
            label.textContent = text;
        });

        var guide = null;
        var dots = [];
        if (config.type === 'line') {
            config.series.forEach(function (series) {
                var path = series.values.map(function (value, index) {
                    return (index ? 'L' : 'M') + x(index).toFixed(1) + ' ' + y(value).toFixed(1);
                }).join(' ');
                svg('path', { d: path, fill: 'none', stroke: series.color, 'stroke-width': 2,
                              'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, root);
            });
            guide = svg('line', { y1: margin.top, y2: margin.top + plotH, 'class': 'guide', visibility: 'hidden' }, root);
            dots = config.series.map(function (series) {
                return svg('circle', { r: 4.5, fill: series.color, stroke: '#fff', 'stroke-width': 2, visibility: 'hidden' }, root);
            });
        } else {
            var group = Math.min(band * 0.72, 22 * config.series.length);
            var gap = config.series.length > 1 ? 2 : 0;
            var barW = Math.max((group - gap * (config.series.length - 1)) / config.series.length, 1);
            config.series.forEach(function (series, order) {
                series.values.forEach(function (value, index) {
                    if (!value) return;
                    var x0 = x(index) - group / 2 + order * (barW + gap);
                    var y0 = Math.min(y(value), y(0));
                    var h = Math.max(Math.abs(y(value) - y(0)), 1);
                    var r = Math.min(3, barW / 2, h);
                    // Yalnızca veri ucu yuvarlatılır; taban eksene düz oturur.
                    svg('path', { fill: series.color, d:
                        'M' + x0 + ' ' + (y0 + h) + 'V' + (y0 + r) + 'q0 ' + -r + ' ' + r + ' ' + -r +
                        'h' + (barW - 2 * r) + 'q' + r + ' 0 ' + r + ' ' + r + 'V' + (y0 + h) + 'Z' }, root);
                });
            });
        }

        var tip = html('div', 'chart-tip', host);
        tip.hidden = true;

        function show(index) {
            tip.textContent = '';
            html('b', '', tip).textContent = (config.tips || config.labels)[index];
            config.series.forEach(function (series) {
                var row = html('div', '', tip);
                var name = html('span', '', row);
                swatch(series.color, name);
                name.appendChild(document.createTextNode(series.name));
                html('span', '', row).textContent = money(series.values[index]);
            });
            tip.hidden = false;
            var left = x(index) + 12;
            if (left + tip.offsetWidth > width) left = x(index) - 12 - tip.offsetWidth;
            tip.style.left = Math.max(left, 0) + 'px';
            tip.style.top = margin.top + 'px';
            if (guide) {
                guide.setAttribute('x1', x(index));
                guide.setAttribute('x2', x(index));
                guide.setAttribute('visibility', 'visible');
                dots.forEach(function (dot, order) {
                    dot.setAttribute('cx', x(index));
                    dot.setAttribute('cy', y(config.series[order].values[index]));
                    dot.setAttribute('visibility', 'visible');
                });
            }
        }

        function hide() {
            tip.hidden = true;
            if (guide) guide.setAttribute('visibility', 'hidden');
            dots.forEach(function (dot) { dot.setAttribute('visibility', 'hidden'); });
        }

        // Her kova için tam yükseklikte görünmez bir hedef: işaretin kendisinden büyük.
        config.labels.forEach(function (_, index) {
            var target = svg('rect', { x: margin.left + band * index, y: margin.top, width: band, height: plotH,
                                       fill: 'transparent', 'class': 'band' }, root);
            target.addEventListener('pointerenter', function () { show(index); });
            target.addEventListener('pointerleave', hide);
        });
    }

    function mount(host) {
        var config = JSON.parse(document.getElementById(host.dataset.source).textContent);
        if (config.series.length > 1) {
            var legend = html('div', 'chart-legend');
            config.series.forEach(function (series) {
                var item = html('span', '', legend);
                swatch(series.color, item);
                item.appendChild(document.createTextNode(series.name));
            });
            host.parentNode.insertBefore(legend, host);
        }
        render(host, config);
        var pending;
        window.addEventListener('resize', function () {
            clearTimeout(pending);
            pending = setTimeout(function () { render(host, config); }, 120);
        });
    }

    document.querySelectorAll('.chart[data-source]').forEach(mount);
})();
