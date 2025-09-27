import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
import datetime

def plot_sepsis_timeline(events):
    """
    Plot a timeline chart illustrating the automated sepsis detection and intervention workflow.

    Args:
        events (list of dict): Each dict contains:
            - 'timestamp' (datetime): Event timestamp
            - 'event_type' (str): One of ['monitoring_start', 'detection_trigger', 'care_pathway', 'alert_generated', 'lab_tool', 'pharma_tool', 'monitoring_10min', 'notification']
            - 'label' (str): Description of the event
    """
    # Sort events by timestamp
    events = sorted(events, key=lambda e: e['timestamp'])

    # Map event types to y positions and colors
    event_y = {
        'monitoring_start': 8,
        'detection_trigger': 7,
        'alert_generated': 6,
        'lab_tool': 5,
        'pharma_tool': 4,
        'monitoring_10min': 3,
        'notification': 2,
        'care_pathway': 1
    }
    event_colors = {
        'monitoring_start': 'blue',
        'detection_trigger': 'orange',
        'alert_generated': 'red',
        'lab_tool': 'cyan',
        'pharma_tool': 'magenta',
        'monitoring_10min': 'brown',
        'notification': 'purple',
        'care_pathway': 'green'
    }
    event_markers = {
        'monitoring_start': 'o',
        'detection_trigger': 's',
        'alert_generated': 'D',
        'lab_tool': 'P',
        'pharma_tool': '*',
        'monitoring_10min': 'X',
        'notification': 'v',
        'care_pathway': '^'
    }

    fig, ax = plt.subplots(figsize=(12, 6))

    # Plot each event
    for event in events:
        x = event['timestamp']
        y = event_y[event['event_type']]
        color = event_colors[event['event_type']]
        marker = event_markers[event['event_type']]
        ax.scatter(x, y, color=color, marker=marker, s=100, zorder=3)
        ax.annotate(event['label'], (x, y), textcoords="offset points", xytext=(0,10), ha='center', fontsize=9)

    # Set y-axis labels
    y_labels = ['Care pathway generated (severity classified)',
                'Notification sent to clinicians',
                'Monitoring for 3 minutes',
                'Pharma tool starts antibiotics',
                'Lab tool draws labs',
                'Sepsis alert generated and logged',
                'SIRS and SOFA detection triggers',
                'Continuous patient vitals monitoring start']
    ax.set_yticks(list(event_y.values()))
    ax.set_yticklabels(y_labels)

    # Format x-axis as time
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())

    plt.xlabel('Time')
    plt.title('Automated Sepsis Detection and Intervention Workflow Timeline')
    plt.grid(axis='x', linestyle='--', alpha=0.7)

    # Create legend
    legend_elements = [Line2D([0], [0], marker=event_markers[etype], color='w', label=etype.replace('_', ' ').title(),
                              markerfacecolor=event_colors[etype], markersize=10) for etype in event_y.keys()]
    ax.legend(handles=legend_elements, loc='upper right')

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    # Example simulated timestamps based on actual system workflow
    base_time = datetime.datetime.now()

    example_events = [
        {'timestamp': base_time, 'event_type': 'monitoring_start', 'label': 'Continuous vitals monitoring started'},
        {'timestamp': base_time + datetime.timedelta(seconds=30), 'event_type': 'detection_trigger', 'label': 'SIRS & SOFA criteria met (detection triggered)'},
        {'timestamp': base_time + datetime.timedelta(seconds=60), 'event_type': 'care_pathway', 'label': 'Care pathway generated (severity classified)'},
        {'timestamp': base_time + datetime.timedelta(seconds=90), 'event_type': 'alert_generated', 'label': 'Sepsis alert generated and logged'},
        {'timestamp': base_time + datetime.timedelta(seconds=120), 'event_type': 'lab_tool', 'label': 'Lab tool draws labs'},
        {'timestamp': base_time + datetime.timedelta(seconds=150), 'event_type': 'pharma_tool', 'label': 'Pharma tool starts antibiotics'},
        {'timestamp': base_time + datetime.timedelta(seconds=330), 'event_type': 'monitoring_10min', 'label': 'Monitoring for 3 minutes'},
        {'timestamp': base_time + datetime.timedelta(seconds=360), 'event_type': 'notification', 'label': 'Clinician notification sent (dashboard alert)'},
    ]

    plot_sepsis_timeline(example_events)
