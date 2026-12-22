const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createRequire } = require('node:module');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const ts = require('typescript');

const pluginPath = 'plugins/catalog-unprocessed-entities/src';
const componentPath = `${pluginPath}/components/FailedEntities.tsx`;
const dateFields = ['last_discovery_at', 'next_update_at'];
const options = {
  module: ts.ModuleKind.CommonJS,
  target: ts.ScriptTarget.ES2022,
  jsx: ts.JsxEmit.React,
  esModuleInterop: true,
};

function transpile(source, fileName) {
  return ts.transpileModule(source, { compilerOptions: options, fileName }).outputText;
}

function loadRenderers(workspace) {
  let row;
  let displayed;
  const shell = () => null;
  // Stand in for the table UI while calling the actual cell renderers supplied by FailedEntities.
  function Table({ columns, data }) {
    const cells = dateFields.map(field => {
      const column = columns.find(item => item.field === field);
      if (!column || typeof column.render !== 'function') {
        throw new Error(`Missing the production renderer for ${field}`);
      }
      const content = column.render(data[0]);
      displayed[field] = content;
      return React.createElement('td', { key: field }, content);
    });
    return React.createElement('table', null, React.createElement('tbody', null,
      React.createElement('tr', null, ...cells)));
  }
  const ui = {
    '@backstage/core-components': { Table, ErrorPanel: shell, MarkdownContent: shell, Progress: shell },
    '@material-ui/core/Box': shell,
    '@material-ui/core/Typography': shell,
    '@material-ui/core/IconButton': shell,
    '@material-ui/core/styles': { makeStyles: () => () => ({}) },
    '@material-ui/icons/Delete': shell,
    '@backstage/core-plugin-api': { alertApiRef: {}, useApi: () => ({}) },
    '../api': { catalogUnprocessedEntitiesApiRef: {} },
    './EntityDialog': { EntityDialog: shell },
    './DeleteEntityConfirmationDialog': { DeleteEntityConfirmationDialog: shell },
    'react-use/esm/useAsync': () => ({ loading: false, value: { entities: [row] } }),
  };
  const file = path.join(workspace, componentPath);
  const workspaceRequire = createRequire(file);
  const requireComponent = id => {
    if (Object.hasOwn(ui, id)) return ui[id];
    return id.startsWith('.') ? workspaceRequire(id) : require(id);
  };
  const module = { exports: {} };
  const code = transpile(fs.readFileSync(file, 'utf8'), file);
  vm.runInNewContext(code, { require: requireComponent, module, exports: module.exports, Date }, { filename: file });
  const { FailedEntities } = module.exports;

  function render(field, entity) {
    row = {
      last_discovery_at: '2024-01-15T13:09:10.000Z',
      next_update_at: '2024-01-15T13:09:10.000Z',
      ...entity,
    };
    displayed = {};
    renderToStaticMarkup(React.createElement(FailedEntities));
    if (!Object.hasOwn(displayed, field)) throw new Error(`FailedEntities did not render ${field}`);
    return displayed[field];
  }
  return Object.fromEntries(dateFields.map(field => [field, entity => render(field, entity)]));
}

module.exports = { loadRenderers, pluginPath, transpile };
