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

    property color colorPanel: "#141a2a"
    property color colorAccent: "#f5a623"
    property color colorText: "#e6e9f2"
    property color colorMuted: "#9aa3b2"

    header: ToolBar {
        background: Rectangle { color: window.colorPanel }
        RowLayout {
            anchors.fill: parent
            Label {
                text: "BH Replay Studio — Biblioteca"
                color: window.colorAccent
                font.pixelSize: 20
                font.bold: true
                Layout.leftMargin: 16
            }
            Item { Layout.fillWidth: true }
            TextField {
                id: searchField
                placeholderText: "Buscar jugador..."
                Layout.preferredWidth: 240
                onTextChanged: libraryModel.setTextFilter(text)
            }
            Button {
                text: "Escanear"
                onClicked: libraryModel.scanDefault()
            }
        }
    }

    ListView {
        id: listView
        anchors.fill: parent
        model: libraryModel
        clip: true
        spacing: 4
        delegate: Rectangle {
            width: listView.width
            height: 48
            color: index % 2 === 0 ? "#101525" : "#0b0f1a"
            RowLayout {
                anchors.fill: parent
                anchors.margins: 8
                Text { text: model.stageName; color: window.colorText; Layout.preferredWidth: 180 }
                Text { text: model.playlistName; color: window.colorMuted; Layout.preferredWidth: 160 }
                Text { text: model.players; color: window.colorText; Layout.fillWidth: true; elide: Text.ElideRight }
                Text { text: (model.lengthMs / 1000).toFixed(0) + "s"; color: window.colorMuted; Layout.preferredWidth: 60 }
            }
        }
    }

    Text {
        anchors.centerIn: parent
        visible: libraryModel.rowCount() === 0
        text: "Sin replays indexados. Pulsá «Escanear»."
        color: window.colorMuted
        font.pixelSize: 18
    }
}

