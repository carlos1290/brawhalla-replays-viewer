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
                text: "BH Replay Studio"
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

    RowLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 8

        ListView {
            id: listView
            Layout.fillWidth: true
            Layout.fillHeight: true
            model: libraryModel
            clip: true
            spacing: 2
            delegate: Rectangle {
                width: listView.width
                height: 44
                color: ListView.isCurrentItem ? "#1f2a44" : (index % 2 === 0 ? "#101525" : "#0b0f1a")
                MouseArea {
                    anchors.fill: parent
                    onClicked: {
                        listView.currentIndex = index
                        libraryModel.selectReplay(model.path)
                    }
                }
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 6
                    Text { text: model.stageName; color: window.colorText; Layout.preferredWidth: 160 }
                    Text { text: model.playlistName; color: window.colorMuted; Layout.preferredWidth: 140 }
                    Text { text: model.players; color: window.colorText; Layout.fillWidth: true; elide: Text.ElideRight }
                    Text { text: (model.lengthMs / 1000).toFixed(0) + "s"; color: window.colorMuted; Layout.preferredWidth: 50 }
                }
            }
        }

        Rectangle {
            Layout.preferredWidth: 360
            Layout.fillHeight: true
            color: window.colorPanel
            radius: 12
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 8
                Text { text: "Match Card"; color: window.colorAccent; font.pixelSize: 18; font.bold: true }
                Text { text: "Escenario: " + (libraryModel.selected.stage || ""); color: window.colorText }
                Text { text: "Modo: " + (libraryModel.selected.playlist || ""); color: window.colorText }
                Text { text: "Reglas: " + (libraryModel.selected.rules || ""); color: window.colorMuted; wrapMode: Text.Wrap }
                Text { text: "Resultado: " + (libraryModel.selected.result || ""); color: window.colorText }
                Text { text: "Duración: " + ((libraryModel.selected.lengthMs || 0) / 1000).toFixed(0) + "s"; color: window.colorMuted }
                Button { text: "Cargar timeline"; onClicked: { if (libraryModel.selected.path) timelineModel.load(libraryModel.selected.path) } }
                Repeater {
                    model: libraryModel.selected.players || []
                    delegate: Text {
                        text: modelData.name + " — " + modelData.legends + (modelData.isBot ? " (bot)" : "")
                        color: window.colorText
                        font.pixelSize: 13
                    }
                }
                ListView {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 200
                    model: timelineModel
                    clip: true
                    delegate: Text { text: model.timestamp + "ms " + model.player + ": " + model.action; color: window.colorMuted; font.pixelSize: 11 }
                }
                Item { Layout.fillHeight: true }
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

