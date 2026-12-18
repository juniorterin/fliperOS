import QtQuick 2.15
import QtQuick.Window 2.15
import QtWebEngine 1.10

// A casca (gui/fliperos-ui-shell): a pagina do tema e desenhada em lw x lh
// logicos dentro de uma camada (uma textura do tamanho logico), que o Qt
// Quick gira e estica ate a tela na GPU, sem filtro: o mesmo pixel do
// pygame.transform.scale do frontend em pygame.
Window {
    id: win
    visible: true
    visibility: Window.FullScreen
    color: "#0b0b12"     // (the FliperOS black, T.SPACE: the console, this and the page in one colour)

    readonly property bool turned: rot === 90 || rot === -90

    // O texto da pagina e o estado do SDK no log (--dump-at: os testes).
    function dump() {
        web.runJavaScript("JSON.stringify({sdk: typeof window.fliperos, boot: !!(window.fliperos && fliperos.boot), " +
                          "size: [innerWidth, innerHeight, document.documentElement.clientHeight, " +
                          "document.body ? document.body.getBoundingClientRect().height : 0], " +
                          "text: document.body ? document.body.innerText.slice(0, 1500) : ''})",
                          function (r) { shell.text(String(r)) })
    }

    Item {
        id: box
        width: win.turned ? lh : lw
        height: win.turned ? lw : lh
        // Numa tela plana (fitScale, --fit), a escala inteira no meio; no tubo,
        // a tela toda.
        x: fitScale > 0 ? Math.floor((win.width - width * fitScale) / 2) : 0
        y: fitScale > 0 ? Math.floor((win.height - height * fitScale) / 2) : 0
        transform: Scale { xScale: fitScale > 0 ? fitScale : win.width / box.width
                           yScale: fitScale > 0 ? fitScale : win.height / box.height }

        Item {
            id: stage
            width: lw
            height: lh
            anchors.centerIn: parent
            rotation: rot
            layer.enabled: true
            layer.smooth: smoothLayer
            layer.mipmap: false

            WebEngineView {
                id: web
                objectName: "web"
                anchors.fill: parent
                url: startUrl
                backgroundColor: "#0b0b12"
                settings.showScrollBars: false
                settings.playbackRequiresUserGesture: false
                settings.focusOnNavigationEnabled: true
                settings.javascriptCanOpenWindows: false
                settings.javascriptCanAccessClipboard: false
                settings.localContentCanAccessRemoteUrls: false
                settings.localContentCanAccessFileUrls: false
                settings.pluginsEnabled: false
                settings.pdfViewerEnabled: false
                settings.webRTCPublicInterfacesOnly: true
                onLoadingChanged: {
                    shell.loaded(loadRequest.status)
                    if (loadRequest.status === WebEngineView.LoadSucceededStatus)
                        pageUp.start()
                }
                onJavaScriptConsoleMessage: shell.console(level, message, lineNumber, sourceID)
                onRenderProcessTerminated: shell.crashed(terminationStatus, exitCode)
                // Nada de menus de contexto, dialogos de arquivo ou de permissao.
                onContextMenuRequested: request.accepted = true
                onFileDialogRequested: { request.accepted = true; request.dialogReject() }
                onFeaturePermissionRequested: grantFeaturePermission(securityOrigin, feature, false)
                // Uma janela nova pedida (window.open, target=_blank): nao abre.
                onNewViewRequested: {}
                onNavigationRequested: {
                    var u = request.url.toString()
                    if (u.indexOf("http://127.0.0.1:") !== 0 && u.indexOf("data:") !== 0 && u.indexOf("about:") !== 0)
                        request.action = WebEngineView.IgnoreRequest
                }
            }

            // A ampulheta do canto e a etapa ao lado (o backend escreve os
            // PNGs), do primeiro quadro da casca ate a pagina carregar: a
            // pagina continua com a dela, no mesmo lugar (V.loader).
            Item {
                id: splash
                anchors.fill: parent
                visible: loadingPrefix !== ""
                property int tick: 0
                Timer {
                    id: pageUp
                    interval: 120
                    onTriggered: splash.visible = false
                }
                Timer {
                    interval: 111
                    running: splash.visible
                    repeat: true
                    onTriggered: splash.tick++
                }
                Image {
                    // (de 0 a 3 pontinhos, 3 por segundo; relido: o backend troca a etapa)
                    source: splash.visible ? loadingPrefix + "-" + (Math.floor(splash.tick / 3) % 4) + ".png?" + splash.tick : ""
                    cache: false
                    smooth: false
                    x: hgX - 14 - width
                    y: hgY - 3
                }
                Image {
                    source: loadingPrefix !== "" ? loadingPrefix + "-glass.png" : ""
                    smooth: false
                    x: hgX - width / 2
                    y: hgY - height / 2
                    // Parada 0,6 s e vira (180 graus em 0,4 s), a cada segundo.
                    SequentialAnimation on rotation {
                        running: splash.visible
                        loops: Animation.Infinite
                        PropertyAction { value: 0 }
                        PauseAnimation { duration: 600 }
                        NumberAnimation { from: 0; to: 180; duration: 400 }
                    }
                }
            }
        }
    }
}
