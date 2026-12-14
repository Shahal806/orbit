from pathlib import Path
def read(name):
    return (Path('src')/name).read_text()
page=read('layout.html').replace('<!--PANELS-->',read('panels.html')).replace('/*CSS*/',read('style.css'))
scripts=['engine','app','tools','formulas','desk']
Path('index.html').write_text(page.replace('/*JS*/','\n'.join(read(x+'.js') for x in scripts)))
