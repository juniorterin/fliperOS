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
        transform: Scale { xScale: win.width / box.width; yScale: win.height / box.height }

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
                onLoadingChanged: shell.loaded(loadRequest.status)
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
        }
    }
}
