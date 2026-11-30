import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    visible: true
    width: 1280
    height: 800
    title: "BH Replay Studio"
    color: "#0b0f1a"

    // Tokens de tema (inspirado en Brawlhalla, sin copiar assets)
    readonly property color colorBg: "#0b0f1a"
    readonly property color colorPanel: "#141a2a"
    readonly property color colorAccent: "#f5a623"
    readonly property color colorText: "#e6e9f2"
    readonly property color colorMuted: "#9aa3b2"

    header: ToolBar {
        background: Rectangle { color: window.colorPanel }
        RowLayout {
            anchors.fill: parent
            Label {
                text: "BH Replay Studio"
                color: window.colorAccent
                font.pixelSize: 20
                font.bold: true
                Layout.leftMargin: 16
            }
            Item { Layout.fillWidth: true }
        }
    }

    Text {
        anchors.centerIn: parent
        text: "Biblioteca de replays"
        color: window.colorText
        font.pixelSize: 24
    }
}
