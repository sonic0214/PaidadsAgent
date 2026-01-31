"""
Command Line Interface for Google Ads Agent

Provides command-line access to agent functionality.
"""

import click
import asyncio
import json
import sys
import os
from pathlib import Path
from datetime import datetime, timedelta

from .agent import GoogleAdsAgent
from .config.manager import ConfigManager


@click.group()
@click.option('--config', '-c', default='config/optimization.yaml', 
              help='Path to configuration file')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def cli(ctx, config, verbose):
    """Google Ads Automation Agent CLI"""
    ctx.ensure_object(dict)
    ctx.obj['config_path'] = config
    ctx.obj['verbose'] = verbose
    
    if verbose:
        import logging
        logging.basicConfig(level=logging.DEBUG)


@cli.command()
@click.option('--customer-id', required=True, help='Google Ads customer ID')
@click.option('--client-secrets', required=True, help='Path to OAuth client secrets JSON')
@click.option('--campaigns', help='Comma-separated list of campaign IDs')
@click.option('--type', 'opt_type', default='full', 
              type=click.Choice(['full', 'campaign', 'ad_group', 'keyword', 'budget']),
              help='Type of optimization to run')
@click.option('--auto-execute', is_flag=True, help='Automatically execute decisions')
@click.pass_context
def optimize(ctx, customer_id, client_secrets, campaigns, opt_type, auto_execute):
    """Run single optimization cycle"""
    async def _optimize():
        try:
            # Initialize agent
            agent = GoogleAdsAgent(ctx.obj['config_path'])
            
            # Authenticate
            auth_success = await agent.authenticate(client_secrets, customer_id)
            if not auth_success:
                click.echo("Authentication failed", err=True)
                return 1
            
            # Parse campaign IDs
            campaign_ids = campaigns.split(',') if campaigns else None
            
            # Run optimization
            click.echo(f"Running {opt_type} optimization for customer {customer_id}")
            
            results = await agent.run_optimization_cycle(
                customer_id=customer_id,
                campaign_ids=campaign_ids,
                optimization_type=opt_type
            )
            
            if results['success']:
                click.echo("✅ Optimization completed successfully")
                
                # Display summary
                summary = results['optimization_summary']
                click.echo(f"Generated {summary['total_decisions']} decisions")
                click.echo(f"High confidence decisions: {summary['high_confidence_decisions']}")
                
                # Display decision types
                if summary['decision_types']:
                    click.echo("\nDecision breakdown:")
                    for action_type, count in summary['decision_types'].items():
                        click.echo(f"  {action_type}: {count}")
                
                # Save results to file
                output_file = f"optimization_results_{customer_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(output_file, 'w') as f:
                    json.dump(results, f, indent=2, default=str)
                click.echo(f"\nDetailed results saved to: {output_file}")
                
                if auto_execute:
                    click.echo("\n⚠️  Auto-execution not yet implemented")
                    
            else:
                click.echo(f"❌ Optimization failed: {results.get('error')}", err=True)
                return 1
            
            await agent.shutdown()
            return 0
            
        except Exception as e:
            click.echo(f"❌ Error: {str(e)}", err=True)
            return 1
    
    # Run async function
    exit_code = asyncio.run(_optimize())
    sys.exit(exit_code)


@cli.command()
@click.option('--customer-id', required=True, help='Google Ads customer ID')
@click.option('--client-secrets', required=True, help='Path to OAuth client secrets JSON')
@click.option('--interval', default=6, help='Hours between optimization cycles')
@click.option('--campaigns', help='Comma-separated list of campaign IDs')
@click.pass_context
def daemon(ctx, customer_id, client_secrets, interval, campaigns):
    """Start daemon mode for continuous optimization"""
    async def _daemon():
        try:
            # Initialize agent
            agent = GoogleAdsAgent(ctx.obj['config_path'])
            
            # Authenticate
            auth_success = await agent.authenticate(client_secrets, customer_id)
            if not auth_success:
                click.echo("Authentication failed", err=True)
                return 1
            
            # Parse campaign IDs
            campaign_ids = campaigns.split(',') if campaigns else None
            
            # Start automated optimization
            click.echo(f"Starting automated optimization for customer {customer_id}")
            click.echo(f"Optimization interval: {interval} hours")
            
            success = await agent.start_automated_optimization(
                customer_id=customer_id,
                interval_hours=interval,
                campaign_ids=campaign_ids
            )
            
            if not success:
                click.echo("Failed to start automated optimization", err=True)
                return 1
            
            click.echo("✅ Automated optimization started")
            click.echo("Press Ctrl+C to stop")
            
            try:
                # Keep daemon running
                while True:
                    await asyncio.sleep(60)  # Check every minute
                    
                    # Get status
                    status = agent.get_agent_status()
                    active_workflows = status.get('active_workflows', 0)
                    
                    if active_workflows == 0:
                        click.echo("⚠️  No active workflows detected")
                        break
                        
            except KeyboardInterrupt:
                click.echo("\n🛑 Stopping automated optimization...")
                await agent.stop_automated_optimization(customer_id)
                click.echo("✅ Stopped")
            
            await agent.shutdown()
            return 0
            
        except Exception as e:
            click.echo(f"❌ Error: {str(e)}", err=True)
            return 1
    
    # Run async function
    exit_code = asyncio.run(_daemon())
    sys.exit(exit_code)


@cli.command()
@click.option('--customer-id', required=True, help='Google Ads customer ID')
@click.option('--client-secrets', required=True, help='Path to OAuth client secrets JSON')
@click.option('--days', default=30, help='Number of days to include in report')
@click.option('--include-forecasts', is_flag=True, help='Include ML performance forecasts')
@click.option('--output', help='Output file path (JSON format)')
@click.pass_context
def report(ctx, customer_id, client_secrets, days, include_forecasts, output):
    """Generate performance report"""
    async def _report():
        try:
            # Initialize agent
            agent = GoogleAdsAgent(ctx.obj['config_path'])
            
            # Authenticate
            auth_success = await agent.authenticate(client_secrets, customer_id)
            if not auth_success:
                click.echo("Authentication failed", err=True)
                return 1
            
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            date_range = (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
            
            click.echo(f"Generating performance report for customer {customer_id}")
            click.echo(f"Date range: {date_range[0]} to {date_range[1]}")
            
            # Generate report
            report_data = await agent.get_performance_report(
                customer_id=customer_id,
                date_range=date_range,
                include_forecasts=include_forecasts
            )
            
            if 'error' in report_data:
                click.echo(f"❌ Report generation failed: {report_data['error']}", err=True)
                return 1
            
            # Display summary
            summary = report_data.get('performance_summary', {})
            overview = summary.get('overview', {})
            
            if overview:
                click.echo("\n📊 Performance Overview:")
                click.echo(f"Total Impressions: {overview.get('total_impressions', 0):,}")
                click.echo(f"Total Clicks: {overview.get('total_clicks', 0):,}")
                click.echo(f"Total Cost: ${overview.get('total_cost', 0):.2f}")
                click.echo(f"Total Conversions: {overview.get('total_conversions', 0):.1f}")
                click.echo(f"Overall CTR: {overview.get('overall_ctr', 0):.3%}")
                click.echo(f"Overall CPC: ${overview.get('overall_cpc', 0):.2f}")
                click.echo(f"Overall ROAS: {overview.get('overall_roas', 0):.2f}")
            
            # Campaign summary
            campaigns = summary.get('campaigns', {})
            if campaigns:
                click.echo(f"\n📈 Campaigns: {campaigns.get('total_count', 0)} total, {campaigns.get('active_count', 0)} active")
            
            # Save report
            output_file = output or f"performance_report_{customer_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(output_file, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            click.echo(f"\n✅ Report saved to: {output_file}")
            
            await agent.shutdown()
            return 0
            
        except Exception as e:
            click.echo(f"❌ Error: {str(e)}", err=True)
            return 1
    
    # Run async function
    exit_code = asyncio.run(_report())
    sys.exit(exit_code)


@cli.command()
@click.pass_context
def status(ctx):
    """Show agent status and configuration"""
    try:
        config_manager = ConfigManager(ctx.obj['config_path'])
        
        # Check if config file exists
        if not Path(ctx.obj['config_path']).exists():
            click.echo(f"❌ Configuration file not found: {ctx.obj['config_path']}")
            click.echo("Run 'google-ads-agent init' to create a sample configuration")
            return
        
        # Load and validate config
        try:
            config = config_manager.load_config()
            click.echo("✅ Configuration loaded successfully")
        except Exception as e:
            click.echo(f"❌ Configuration error: {str(e)}")
            return
        
        # Show key configuration values
        click.echo(f"\n📄 Configuration: {ctx.obj['config_path']}")
        
        # Optimization settings
        opt_config = config.get('optimization', {})
        click.echo(f"\n🎯 Optimization Settings:")
        click.echo(f"  Enabled: {opt_config.get('enabled', True)}")
        click.echo(f"  Min Confidence: {opt_config.get('min_confidence', 0.6)}")
        click.echo(f"  Risk Tolerance: {opt_config.get('risk_tolerance', 'medium')}")
        
        # API settings
        api_config = config.get('api', {}).get('rate_limit', {})
        click.echo(f"\n🔄 API Rate Limiting:")
        click.echo(f"  Requests/minute: {api_config.get('requests_per_minute', 10000)}")
        click.echo(f"  Requests/hour: {api_config.get('requests_per_hour', 1000000)}")
        
        # Check credentials
        if config_manager.validate_credentials():
            click.echo("\n🔐 Credentials: ✅ Valid")
        else:
            click.echo("\n🔐 Credentials: ❌ Missing or invalid")
            click.echo("  Update credentials.google_ads section in config file")
        
    except Exception as e:
        click.echo(f"❌ Error checking status: {str(e)}", err=True)


@cli.command()
@click.option('--force', is_flag=True, help='Overwrite existing configuration')
@click.pass_context
def init(ctx, force):
    """Initialize configuration with sample values"""
    try:
        config_path = Path(ctx.obj['config_path'])
        
        if config_path.exists() and not force:
            click.echo(f"❌ Configuration file already exists: {config_path}")
            click.echo("Use --force to overwrite")
            return
        
        # Create directory if needed
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create sample configuration
        config_manager = ConfigManager(str(config_path))
        success = config_manager.create_sample_config()
        
        if success:
            click.echo(f"✅ Sample configuration created: {config_path}")
            click.echo("\n📝 Next steps:")
            click.echo("1. Edit the configuration file with your Google Ads API credentials")
            click.echo("2. Update optimization settings as needed")
            click.echo("3. Run 'google-ads-agent status' to validate configuration")
        else:
            click.echo("❌ Failed to create sample configuration", err=True)
            
    except Exception as e:
        click.echo(f"❌ Error initializing configuration: {str(e)}", err=True)


@cli.command()
@click.option('--key', required=True, help='Configuration key (dot notation)')
@click.option('--value', help='New value (omit to show current value)')
@click.pass_context
def config_get_set(ctx, key, value):
    """Get or set configuration value"""
    try:
        config_manager = ConfigManager(ctx.obj['config_path'])
        config = config_manager.load_config()
        
        if value is None:
            # Get value
            current_value = config_manager.get_config_value(key)
            if current_value is not None:
                click.echo(f"{key} = {current_value}")
            else:
                click.echo(f"❌ Key not found: {key}")
        else:
            # Set value
            success = config_manager.set_config_value(key, value)
            if success:
                success = config_manager.save_config()
                if success:
                    click.echo(f"✅ Updated {key} = {value}")
                else:
                    click.echo("❌ Failed to save configuration", err=True)
            else:
                click.echo(f"❌ Failed to set {key}", err=True)
                
    except Exception as e:
        click.echo(f"❌ Error: {str(e)}", err=True)


def main():
    """Main CLI entry point"""
    cli()


if __name__ == '__main__':
    main()